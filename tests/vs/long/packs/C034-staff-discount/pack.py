"""Six faults behind one list of complaints about the discount of the staff. The list marks a leaver on the day the notice
comes, and since day -12 HR sends notices ahead. The prices leave out the groups by their old codes, and since day -10 the
checkout sends a tree. The room reads a period as half open, so nothing handed over on its last day gets a credit. It gives
back what an article earned, also from somebody far above the ceiling. The pay report puts a give-back in the four weeks
the goods come back in, and it leaves out what comes after a report was made. The team orders put back the whole price. The
weekly transfer and the new ceiling are the false leads."""
import builtins
import datetime as dt
import re
import sqlite3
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
_PANTRY, _SEND = "settlement_worker/staff_pantry/run.py", "settlement_worker/staff_pay/send.py"
LIST, PRICES = "staff: who is on the list, from the notices of HR", "staff: the discount on an order"
ROOM, PAY = "room: the discount as a credit after the handover", "pay: the open credits, on Tuesdays and Fridays"
PAYROLL, COUNTS = "books: the discount is taxable pay", "counts: how much comes back"
BACK, GROUPS = "list: somebody who comes back is on it again", "prices: exclusions by product group"
CEILING, EDGE = "room: a ceiling per period", "room: periods are half open ranges"
TEAM, CAP = "pantry: team orders against the budget of a shop", "room: give back what the article earned"
PANTRY_CAP, CARRY = "pantry: what comes back goes back at its price", "books: a give-back counts in the four weeks it comes in"
STAYS, WEEKLY = "books: a sent report is final", "pay: once a week, on Thursdays, less what was given back"
SAID = "room: the ceiling on the line of a credit"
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
         "- `periods` are four weeks each, from `first_day` up to and including `last_day`, with the ceiling of that "
         "period. It\n  is what the discount of one person can come to in the period.\n"),
        ("docs/staff_room.md", "with its `id`, its `first_day` and its `last_day`.",
         "with its `id`, its `first_day`, its `last_day` and its ceiling in `ceiling_cents`."),
        ("tests/test_staff_room.py", "'2026-02-01')\")", "'2026-02-01', 4000)\")"),
        ("tests/test_staff_room.py", "'2026-03-01')\")", "'2026-03-01', 3000)\")"),
        ("tests/test_staff_room.py", "[3000, 0])", "[3000, 1000])"),
    ]),
    (SW, "2026-01-27T09:30", "Sander Kuipers", EDGE, [
        (_RUN, 'return conn.execute("SELECT * FROM periods WHERE ? BETWEEN first_day AND last_day", (day,)).fetchone()\n',
         'return conn.execute("SELECT * FROM periods WHERE ? >= first_day AND ? < last_day", (day, day)).fetchone()\n'),
    ]),
    (SW, "2026-01-29T14:10", "Sander Kuipers", TEAM, _files(SW, "staff_pantry", "run", "__main__")),
    (SW, "2026-02-03T10:50", "Sander Kuipers", CAP, [
        (_RUN, '            cents = max(0, net(conn, credit["staff"], credit["period"]) - target(conn, credit["staff"], '
         'credit["period"], rate))\n',
         '            line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND line = ?",\n'
         '                                (row["order_no"], row["line"])).fetchone()\n'
         '            cents = line["cents"] * rate // 100 if line["eligible"] else 0\n'),
    ]),
    (SW, "2026-02-05T09:15", "Sander Kuipers", PANTRY_CAP, [
        (_PANTRY, '            gone, given = conn.execute("SELECT COALESCE(SUM(r.cents), 0), COALESCE(SUM(g.cents), 0) FROM givebacks g "\n'
         '                                       "JOIN returns r ON r.id = g.return_id WHERE g.order_no = ?", (row["order_no"],)).fetchone()\n'
         '            cents = max(0, order["paid"] - (order["cents"] - gone - row["cents"]) - given)\n',
         '            cents = row["cents"] if order["paid"] else 0\n'),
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
    (LS, "2026-02-16T15:20", "Noor Haddou", CARRY, [
        (_BOOK, 'SELECT g.return_id, g.staff, g.cents, c.period FROM givebacks g JOIN credits c ',
         'SELECT g.return_id, g.staff, g.cents, g.day, c.period FROM givebacks g JOIN credits c '),
        (_BOOK, '        _add(conn, row["return_id"], 0, "giveback", row["staff"], row["period"], -row["cents"], day)\n',
         '        came = room.execute("SELECT id FROM periods WHERE ? BETWEEN first_day AND last_day", (row["day"],)).fetchone()\n'
         '        _add(conn, row["return_id"], 0, "giveback", row["staff"], came["id"] if came else row["period"], -row["cents"],\n'
         '             day)\n'),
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
POINTS_DAY, HR_DAY, CEILING_DAY, TREE_DAY, WEEKLY_DAY, SAID_DAY = -24, -12, -12, -10, -9, -13
FIRST_DAY, REPORT_DAY = -40, -9
PERIODS = (("PP-3", -40, -13, 3000), ("PP-4", -12, 15, 4000), ("PP-5", 16, 43, 4000))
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


def released(s, said, without=()):
    """The released code of the pack as modules of their own, so that the world is what it really does. Without takes
    commits back out: what ran before their release."""
    found = {}

    def load(name):
        if name not in found:
            module = found[name] = types.ModuleType(name)
            repo, path = name.split(".")[0].replace("_", "-"), name.replace(".", "/")
            source = s.pack.sources[repo].get(path + ".py", s.pack.sources[repo].get(path + "/__init__.py", ""))
            for _, _, _, subject, changes in COMMITS:
                if subject in without:
                    for where, old, new in changes:
                        if where == path + ".py":
                            assert new in source, (subject, where)
                            source = source.replace(new, old)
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
        silent = []  # what the code of a shadow run says goes nowhere
        self.room_before = released(s, self.said, without=(SAID,))("settlement_worker.staff_room.run")
        self.send_before = released(s, self.said, without=(WEEKLY,))("settlement_worker.staff_pay.send")
        self.room_right = released(s, silent, without=(CAP,))("settlement_worker.staff_room.run")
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
        self.capped = {}  # return id -> what the right rule would have taken off
        self.made = {}  # (table, id) -> when the job wrote the record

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
        for n, ident in enumerate(order[24:104]):  # told ahead by the new system
            day = r.between(HR_DAY + 1, -3)
            day -= weekday(day) == 6
            last = day + r.between(3, 20)
            self.employees[ident].update(last=last, noticed=s.at(day, "09:00") + 1000 * r.between(0, 25000), often=r.chance(0.6))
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
                order["due"] = due = next_workday(day)
                order["entitled"] = person["last"] is None or day <= person["last"]
                order["done"] = s.at(due, "07:00") + 1000 * r.between(0, 10 * 3600)
                order["received"] = order["done"] + 1000 * r.between(30, 900)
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
                if r.chance(0.12):
                    visits.append((order["done"] + 1000 * r.between(30, 200), [r.between(1, lines)]))
            elif r.chance(0.36):
                first = due + r.between(0, 8)
                taken = list(range(1, lines + 1))
                shuffle(r, taken)
                many = r.between(1, 2) if lines > 2 else 1
                ms = s.at(first, "09:00") + 1000 * r.between(0, 9 * 3600)
                visits.append((max(ms, order["done"] + 600000), taken[:many]))
                if r.chance(0.35) and lines > many:
                    second = first + r.between(1, 6)
                    visits.append((s.at(second, "09:00") + 1000 * r.between(0, 9 * 3600), taken[many:many + 1]))
            for ms, chosen in visits:
                for place, line in enumerate(chosen):
                    found.append((ms + 4000 * place, ident, line))
        ids = s.stream("return ids").between(52000, 57000)
        for ms, ident, line in sorted(found):
            if ms <= s.end and self.orders[ident]["received"] < ms:
                ids += 1
                self.returns.append({"id": "SR-%d" % ids, "order": ident, "line": line, "ms": ms})

    # -- the days ---------------------------------------------------------------------------------

    def place(self, order):
        s, r = self.s, self.s.stream("placed", order["order"])
        tree = order["day"] >= TREE_DAY
        message = {"order": order["order"], "staff": order["staff"], "at": s.stamp(order["ms"]),
                   "lines": [{"sku": x["sku"], "group": x["new"] if tree else x["old"], "cents": x["cents"]}
                             for x in order["lines"]]}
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

    def hand_over(self, order):
        s = self.s
        if order["received"] > s.end:
            return
        self.room.execute("INSERT INTO handovers VALUES (?, 1, 'h1', ?)", (order["order"], s.stamp(order["received"])))
        self.out("staff-room", "sr-1", order["received"] + 200, "feed", "handover taken order=%s part=1 hall=h1" %
                 order["order"])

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
        ran = s.at(day, "02:00")
        before = {row[0] for row in self.room.execute("SELECT return_id FROM givebacks")}
        credited = {row[0] for row in self.room.execute("SELECT id FROM credits")}
        self.room.commit()
        shadow = sqlite3.connect(":memory:")
        shadow.row_factory = sqlite3.Row
        self.room.backup(shadow)
        code = self.room_before if ran < s.at(SAID_DAY, "10:15") else self.room_run
        code.run(self.room, today, RATE)
        self.flush("staff-room", "sr-1", ran + r.between(300, 3000), "run")
        self.room_right.run(shadow, today, RATE)
        right = {row["return_id"]: row["cents"] for row in shadow.execute("SELECT * FROM givebacks")}
        for row in self.room.execute("SELECT return_id, cents FROM givebacks"):
            if row[0] not in before:
                self.made[("givebacks", row[0])] = ran
                if row[1] != right[row[0]]:
                    self.capped[row[0]] = right[row[0]]
        for row in self.room.execute("SELECT id FROM credits"):
            if row[0] not in credited:
                self.made[("credits", row[0])] = ran
        shadow.close()
        self.pantry_run.run(self.pantry, today)
        self.flush("staff-pantry", "pn-1", s.at(day, "02:20") + r.between(300, 3000), "run")
        self.book.run(self.payroll, self.room, today)
        self.flush("staff-payroll", "py-1", s.at(day, "03:00") + r.between(300, 3000), "book")
        old = s.at(day, "06:00") < s.at(WEEKLY_DAY, "10:15")
        if weekday(day) in (1, 4) if old else weekday(day) == 3:
            if day < 0:
                (self.send_before if old else self.send).send(self.pay, self.room, today)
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
                paid = cents if r.chance(0.6) else 5 * r.between(100, cents // 5 - 1)
                self.pantry.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", (ident, shop, cents, paid, s.day(day)))
                if r.chance(0.3):
                    back += 1
                    line, value, when = r.between(1, 4), 5 * r.between(40, 60), ms + 7200000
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
            events.append((order["received"], 2, order["order"], 0))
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
                self.hand_over(self.orders[ident])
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
            for _ in range(r.between(1920, 2060) if weekday(day) != 6 else r.between(700, 800)):
                ms = s.at(day, "06:00") + r.between(0, 17 * 3600 * 1000)
                due = next_workday(day) if r.chance(0.7) else day + r.between(2, 7)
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
        self.handed = handed
        self.counted, self.right_lines = {}, {}
        for ident, order in self.orders.items():
            self.counted[ident] = order["due"]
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
        self.net = {}
        for credit in self.credits:
            key = (credit["staff"], credit["period"])
            self.net[key] = self.net.get(key, 0) + credit["cents"]
        for back in self.givebacks:
            key = (back["staff"], self.of_order[back["order_no"]]["period"])
            self.net[key] -= back["cents"]
        self.got = dict(self.net)
        self.paysum = {}
        for item in self.items:
            key = (item["staff"], item["for_period"])
            self.paysum[key] = self.paysum.get(key, 0) + item["cents"]
        self.flags()

    def flags(self):
        """{(staff, period): names of the faults with something wrong there}, and the rows behind each."""
        s = self.s
        self.flag, self.bad = {}, {name: [] for name in ("leave", "group", "edge", "cap", "carry", "late")}

        def mark(name, staff, period, row):
            self.flag.setdefault((staff, period), set()).add(name)
            self.bad[name].append(row)

        ends = {s.day(last) for _, _, last, _ in PERIODS}
        for ident, order in sorted(self.orders.items(), key=lambda kv: kv[1]["ms"]):
            if order["entitled"] and not order["passed"]:
                mark("leave", order["staff"], period_of(self.counted[ident]), order)
            for line, (old, right) in enumerate(zip(order["eligible"], self.right_lines[ident]), 1):
                if old != right:
                    mark("group", order["staff"], period_of(self.counted[ident]), (ident, line))
            if order["entitled"] and order["passed"] and ident in self.handed and ident not in self.of_order \
                    and self.counted[ident] < 0 and s.day(self.counted[ident]) in ends:
                mark("edge", order["staff"], period_of(self.counted[ident]), order)
        items = {item["ref"]: item for item in self.items}
        for back in self.givebacks:
            period = self.of_order[back["order_no"]]["period"]
            if back["return_id"] in self.capped:
                mark("cap", back["staff"], period, back)
            item = items.get(back["return_id"])
            if item is None:
                if back["day"] <= s.day(0):
                    mark("late", back["staff"], period, back)
            elif item["for_period"] != period and back["cents"]:
                mark("carry", back["staff"], period, back)
                self.flag.setdefault((back["staff"], item["for_period"]), set()).add("carry")
        for credit in self.credits:
            assert credit["id"] in items or credit["day"] >= s.day(0), ("a credit without an item", credit["id"])

    def flagged(self, staff):
        return set().union(*[names for (who, _), names in self.flag.items() if who == staff] or [set()])


def complaints(w):
    """The list of HB-2740: [(text, fault or None, staff, order)], each from the records and with one thing behind it."""
    s = w.s
    used = set()
    credits = list(w.credits)
    shuffle(s.stream("who complains"), credits)
    # nothing wrong anywhere behind somebody: no record of theirs that any of the faults touched, no amount that is off
    told = {ident for ident, person in w.employees.items() if person["noticed"] and person["noticed"] >= s.at(HR_DAY)}
    off = {k[0] for k in set(w.target) | set(w.net) if w.net.get(k, 0) != w.target.get(k, 0)}
    off |= {k[0] for k in set(w.got) | set(w.paysum) if w.paysum.get(k, 0) != w.got.get(k, 0)}
    clean = lambda staff: not w.flagged(staff) and staff not in told | off
    only = lambda staff, name: w.flagged(staff) == {name} and (name == "leave" or staff not in told)
    order = w.orders
    day = lambda offset: s.day(offset)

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

    refused = [(o, o["staff"]) for o in w.bad["leave"] if only(o["staff"], "leave")
               and o["order"] not in w.of_order and w.counted[o["order"]] < 0 and rate_of(o["order"], right) > 0]
    working = [x for x in refused if w.employees[x[1]]["last"] >= 1]

    def stopped(o, staff):
        return ("%s: order %s, placed %s, no discount at all, and on that day they had not stopped yet." % (
            staff, o["order"], day(o["day"])), "leave", staff, o["order"])

    (o, staff), say = either((working, lambda o, staff: (
        "%s: order %s, placed %s, no discount at all. They are still on the rota, I checked this morning." % (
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
            if credit and only(credit["staff"], "group") and o["lines"][line - 1]["name"] in names \
                    and credit["cents"] > rate_of(ident, right) and w.net[key] > w.target[key]:
                yield (credit, o["staff"], o["lines"][line - 1]["name"])

    credit, staff, what = pick(too_much(("wine", "beer")))
    lines.append(("%s got %s on order %s, and part of that order is %s. Is that meant?" % (
        staff, euro(credit["cents"]), credit["order_no"], what), "group", staff, credit["order_no"]))
    credit, staff, what = pick(too_much(("tobacco", "baby milk")))
    lines.append(("Payroll desk: the discount of order %s of %s looks high to me, there is %s in it." % (
        credit["order_no"], staff, what), "group", staff, credit["order_no"]))

    unpaid = [(o, o["staff"]) for o in w.bad["edge"] if only(o["staff"], "edge") and rate_of(o["order"], right) > 0]
    o, staff = pick(unpaid)
    lines.append(("%s: order %s came on %s and there is no discount for it at all, in no transfer either." % (
        staff, o["order"], day(w.counted[o["order"]])), "edge", staff, o["order"]))
    o, staff = pick(unpaid)
    lines.append(("Payroll desk: order %s of %s was handed over on %s. I find no discount for it, not in this period "
                  "and not in the ones before." % (o["order"], staff, day(w.counted[o["order"]])), "edge", staff, o["order"]))

    def shrunk(first_of_order=True):
        for back in sorted(w.bad["cap"], key=lambda x: x["return_id"]):
            credit = w.of_order[back["order_no"]]
            key = (back["staff"], credit["period"])
            first = next(b for b in sorted(w.givebacks, key=lambda b: (b["day"], b["return_id"]))
                         if b["order_no"] == back["order_no"] and b["cents"] > 0) if back["cents"] > 0 else None
            if first is not None and (first["return_id"] == back["return_id"] or not first_of_order) \
                    and only(back["staff"], "cap") \
                    and w.net[key] < w.target[key]:
                yield back, back["staff"]

    back, staff = pick(shrunk())
    lines.append(("%s: brought part of order %s back and %s of discount was taken off, although what they still keep of "
                  "that period is well over what the ceiling needs." % (staff, back["order_no"], euro(back["cents"])),
                  "cap", staff, back["order_no"]))
    back, staff = pick(shrunk(False))
    lines.append(("Shop in %s: %s says the discount of that period was lower after something of order %s was returned, "
                  "although they had bought far more than it takes to fill the ceiling." % (
                      w.employees[staff]["shop"].capitalize(), staff, back["order_no"]), "cap", staff, back["order_no"]))

    report = {(r["period"], r["staff"]): r["cents"] for r in w.reports}

    def carried():
        for back in sorted(w.bad["carry"], key=lambda x: x["return_id"]):
            credit = w.of_order[back["order_no"]]
            mine = [b for b in w.givebacks if b["order_no"] == back["order_no"] and b["cents"] > 0]
            if back["cents"] > 0 and only(back["staff"], "carry") and all(b in w.bad["carry"] for b in mine) \
                    and (credit["period"], back["staff"]) in report:
                yield back, back["staff"]

    back, staff = pick(carried())
    old = w.of_order[back["order_no"]]["period"]
    lines.append(("Payroll desk: the report of the period that ended has %s for %s, and less than that is left of what was "
                  "given for it. Order %s had something returned." % (euro(report[(old, staff)]), staff, back["order_no"]),
                  "carry", staff, back["order_no"]))
    back, staff = pick(carried())
    lines.append(("Payroll desk: the figure of %s for the new period is %s, and what was given in it adds up to %s. "
                  "Look at order %s." % (staff, euro(w.paysum.get((staff, NEW_P), 0)), euro(w.got.get((staff, NEW_P), 0)),
                                         back["order_no"]), "carry", staff, back["order_no"]))

    def missed():
        for back in sorted(w.bad["late"], key=lambda x: x["return_id"]):
            if back["cents"] > 0 and only(back["staff"], "late"):
                yield back, back["staff"]

    when = {row["id"]: day((row["ms"] - s.at(0)) // DAY_MS) for row in w.returns}
    back, staff = pick(missed())
    lines.append(("%s brought part of order %s back on %s. The report that went to payroll still has all of it, and nothing "
                  "since takes it off." % (staff, back["order_no"], when[back["return_id"]]), "late", staff, back["order_no"]))
    back, staff = pick((b, who) for b, who in missed() if b["day"] < day(0))
    lines.append(("Payroll desk: %s had %s go off the transfer for order %s, but my figures never went down." % (
        staff, euro(back["cents"]), back["order_no"]), "late", staff, back["order_no"]))

    # nothing wrong
    plain = [c for c in credits if clean(c["staff"])]
    full = lambda c: w.net[(c["staff"], c["period"])] == w.periods[c["period"]]["ceiling_cents"]
    cut_right = [(c, c["staff"]) for c in plain if full(c) and c["cents"] < rate_of(c["order_no"], right)]
    c, staff = pick((c, who) for c, who in cut_right if c["cents"] > 0)
    lines.append(("%s: order %s gave %s only, far less than 20 percent of it. Why?" % (staff, c["order_no"], euro(c["cents"])),
                  None, staff, c["order_no"]))
    partner = "It is mostly the partner who orders on that account, and they say they never had the full amount for their own orders."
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
    lines.append(("%s: no discount on the baby milk of order %s. The rest of it had." % (staff, c["order_no"]),
                  None, staff, c["order_no"]))
    c, staff = pick((c, c["staff"]) for c in plain if c["state"] == "open" and c["cents"] > 0
                    and w.counted[c["order_no"]] == -1)
    lines.append(("%s: order %s was delivered on %s and there is no money yet." % (staff, c["order_no"],
                                                                                day(w.counted[c["order_no"]])),
                  None, staff, c["order_no"]))
    waiting = [o for o in order.values() if o["received"] > s.end and clean(o["staff"])]
    fresh = [o for o in waiting if o["staff"] not in used] or [o for o in waiting if o["order"] not in {
        line[3] for line in lines}]
    o = next(iter(sorted(fresh, key=lambda o: o["day"]) or []), None)
    if o is None:
        raise LookupError("no order is waiting")
    used.add(o["staff"])
    lines.append(("%s: ordered %s on %s and no discount is showing for it." % (o["staff"], o["order"], day(o["day"])),
                  None, o["staff"], o["order"]))
    c, staff = pick((c, c["staff"]) for c in plain if order[c["order_no"]]["day"] == PERIODS[1][1] - 1
                    and w.counted[c["order_no"]] >= PERIODS[1][1] and c["cents"] > 0)
    lines.append(("%s: order %s was placed in the old period and counted in the new one. They wanted it in the old." % (
        staff, c["order_no"]), None, staff, c["order_no"]))
    once = {b["order_no"]: b for b in w.givebacks if b["cents"] > 0}
    c, staff = pick((c, c["staff"]) for c in plain if c["order_no"] in once
                    and day(-8) <= once[c["order_no"]]["day"] <= day(-1))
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
               "I think it is the transfer. Since the transfer is only on Thursdays (staff-pay 1.1.0), many credits wait "
               "for the next one and people see less than they should."),
              ("Sanne de Wit", s.at(-2, "09:05"),
               "Or the new ceiling of 40.00 (HB-2748) never came in force and the run still cuts at 30.00. Several say they "
               "were told the ceiling is reached."),
              ("Sanne de Wit", s.at(-1, "16:20"), "%d now. I doubt they are all the same thing, and some may be nothing. "
               "Everybody on the list is waiting for an answer, so I want to know for each what it was." % len(lines))],
             links=(2748, 2749))
    s.ticket(2741, "task", "done", s.on("2026-01-26T09:20"), "Four weeks with a first and a last day",
             "The ceiling runs over periods of four weeks and not over calendar months. Two periods must never both claim "
             "a day.",
             [("Sander Kuipers", s.on("2026-01-27T09:45"), "Periods are half open ranges in the run now, so no day can be "
               "in two of them."),
              ('Joris Feenstra', s.on("2026-01-28T08:30"),
               'For the desk, so that we all say the same: a period runs from its `first_day` through its `last_day`, both '
               'included, and the next one starts the day after. The day an order is handed over decides which of the two it '
               'is in.')])
    s.ticket(2742, "task", "done", s.at(-20, "11:00"), "What comes back after the four weeks are over",
             "The desk asks which four weeks something counts in when it goes back in the ones that follow.",
             [("Noor Haddou", s.at(-20, "14:30"), "The run makes the give-back when the goods come in."),
              ('Joris Feenstra', s.at(-19, "09:15"),
               'What counts for pay is settled by the credit: a give-back belongs to the four weeks of the credit it takes '
               'from, whenever the goods come back. A report that was made is not made again, so what belongs to it goes '
               'into a later one.')])
    s.ticket(2743, "task", "open", s.at(-6, "14:00"), "Team orders can go back at the pickup points",
             "From %s a team order can go back at a pickup point too, one thing at a time and on any day of the fortnight, "
             "like the other orders." % s.day(4),
             [("Noor Haddou", s.at(-5, "09:00"), "The points are set up. Nothing to change on our side as far as I know."),
              ('Joris Feenstra', s.at(-4, "11:40"),
               'Shop managers ask what a budget gets back. Only as far as what the shop keeps of an order drops under what '
               'the budget paid of it, and never more than that. What a budget got wrongly so far stays as it is, budgets '
               'are closed with their month.')],
             links=(2744,))
    s.ticket(2744, "task", "done", s.at(-27, "10:00"), "Returns at any pickup point for two weeks",
             "Until now the driver took one thing back at the door. From now on people can also bring things to a pickup "
             "point, as often as they like, up to 14 days after the delivery.",
             [("Mirela Dobre", s.at(POINTS_DAY, "07:00"), "Open from today."),
              ('Sander Kuipers', s.at(-23, "16:10"),
               'The points send what they scan straight away, and a scanner without a connection sends it again when it '
               'has one. Every return has its own number and the line of the order it is about. ')])
    s.ticket(2745, "task", "done", s.at(-22, "13:00"), "Somebody far above the ceiling brings something back",
             "Shop managers ask what goes off the discount then.",
             [("Sander Kuipers", s.at(-22, "14:10"), "The run makes a give-back for every return."),
              ('Sanne de Wit', s.at(-21, "09:20"),
               'The page of the discount room says it: what a person has got comes down only to what 20 percent of what they '
               'still keep comes to, up to the ceiling. Somebody who still keeps more than the ceiling needs loses nothing.')])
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
    ids = {}

    def out(job, repo, version, subject, by, staging, prod, *tags):
        ids[(job, version)] = [s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by),
                               s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)]

    out("staff-list", CO, "1.0.0", LIST, "Mirela Dobre", -60, -58)
    out("staff-prices", CO, "1.0.0", PRICES, "Mirela Dobre", -58, -56)
    out("staff-room", SW, "1.0.0", ROOM, "Sander Kuipers", -57, -55)
    out("staff-pay", SW, "1.0.0", PAY, "Sander Kuipers", -57, -55)
    out("staff-counts", LS, "1.0.0", COUNTS, "Noor Haddou", -56, -55)
    out("staff-payroll", LS, "1.0.0", PAYROLL, "Noor Haddou", -54, -53)
    out("staff-list", CO, "1.1.0", BACK, "Mirela Dobre", -52, -51)
    out("staff-prices", CO, "1.1.0", GROUPS, "Mirela Dobre", -50, -49)
    out("staff-room", SW, "1.1.0", CEILING, "Sander Kuipers", -49, -48)
    out("staff-pantry", SW, "1.0.0", TEAM, "Sander Kuipers", -48, -47)
    out("staff-room", SW, "1.2.0", EDGE, "Sander Kuipers", -47, -46)
    out("staff-room", SW, "1.3.0", CAP, "Sander Kuipers", -46, -45)
    out("staff-pantry", SW, "1.1.0", PANTRY_CAP, "Sander Kuipers", -45, -44)
    out("staff-payroll", LS, "1.1.0", STAYS, "Noor Haddou", -44, -43)
    out("staff-payroll", LS, "1.2.0", CARRY, "Noor Haddou", -43, -42)
    out("staff-room", SW, "1.4.0", SAID, "Sander Kuipers", SAID_DAY - 2, SAID_DAY)
    out("staff-pay", SW, "1.1.0", WEEKLY, "Sander Kuipers", -11, WEEKLY_DAY, "not-pay")
    return ids


def right_cents(w, leave=True, group=True, edge=True):
    """{credit id: what its run would have given}, night by night. Leave counts the refused orders as they should, group
    the lines, edge the orders of a last day."""
    nights, uncredited = {}, set()
    for ident, order in w.orders.items():
        credit = w.of_order.get(ident)
        if credit:
            nights[(w.made[("credits", credit["id"])], 0, credit["id"])] = (ident, None)
        elif order["entitled"] and ident in w.handed and w.counted[ident] < 0 \
                and (edge if order["passed"] else leave):  # refused, or handed over on a last day
            uncredited.add(ident)
            nights[(w.s.at(w.counted[ident] + 1, "02:00"), 0, ident)] = (ident, None)
    for back in w.givebacks:
        nights[(w.made[("givebacks", back["return_id"])], 1, back["return_id"])] = (back["order_no"], back["return_id"])
    for row in w.returns:
        if row["order"] in uncredited:
            nights[(row["ms"] + 86400000, 1, row["id"])] = (row["order"], row["id"])
    line_of = {row["id"]: row["line"] for row in w.returns}
    net, kept, key_of, found = {}, {}, {}, {}
    for (_, returned, ident), (number, back) in sorted(nights.items()):
        order = w.orders[number]
        if not (order["entitled"] if leave else order["passed"]):
            continue
        counts = [x["cents"] if ok else 0
                  for x, ok in zip(order["lines"], w.right_lines[number] if group else order["eligible"])]
        if not returned:
            key = key_of[number] = (order["staff"], period_of(w.counted[number]))
            kept[key] = kept.get(key, 0) + sum(counts)
        elif number not in key_of:
            continue
        else:
            key = key_of[number]
            kept[key] -= counts[line_of[back] - 1]
        target = min(w.periods[key[1]]["ceiling_cents"], kept[key] * RATE // 100)
        if not returned:
            found[ident] = max(0, target - net.get(key, 0))
            net[key] = net.get(key, 0) + found[ident]
        else:
            net[key] -= max(0, net.get(key, 0) - target)
    return found


def pay_items(w, cap):
    """[(item of the pay report, fault, when it was booked)] for the items that show what a fault did: a give-back that
    took too much, a discount that is not what it should be, and a give-back of nothing in the wrong four weeks."""
    right, credits, backs = right_cents(w), {c["id"]: c for c in w.credits}, {b["return_id"]: b for b in w.givebacks}
    neither = right_cents(w, False, False, False)
    alone = {"f-leave": right_cents(w, True, False, False), "f-group": right_cents(w, False, True, False)}
    found = []
    for item in w.items:
        ref = item["ref"]
        if ref in cap:
            found.append((item["id"], "f-cap", w.made[("givebacks", ref)]))
        if ref in backs and not backs[ref]["cents"] and item["for_period"] != w.of_order[backs[ref]["order_no"]]["period"]:
            found.append((item["id"], "f-carry", w.made[("givebacks", ref)]))
        credit = credits.get(ref)
        if credit and credit["cents"] != right.get(ref, credit["cents"]):
            for fault, cents in sorted(alone.items()):
                if cents.get(ref) != neither.get(ref):
                    found.append((item["id"], fault, w.made[("credits", ref)]))
    return found


def evidence(w):
    """The log lines and records that prove each fault and clear each suspicion, and the first days of each fault."""
    s = w.s
    off = lambda stamp: (dt.date.fromisoformat(stamp[:10]) - dt.date.fromisoformat(s.day(0))).days
    wrong_lines = set(w.bad["group"])
    refused = {o["order"] for o in w.bad["leave"]}
    edge = {o["order"] for o in w.bad["edge"]}
    cap = {b["return_id"] for b in w.bad["cap"]}
    carry = {b["return_id"] for b in w.bad["carry"]}
    late = {b["return_id"] for b in w.bad["late"]}
    carry_items = {i["id"] for i in w.items if i["ref"] in carry}
    order_of = {b["return_id"]: b["order_no"] for b in w.givebacks}
    by_id = {row["id"]: row for row in w.returns}

    def early(tags, moment):
        """What is older than a suspected change shows that the change is not behind it."""
        if moment < s.at(WEEKLY_DAY, "10:15"):
            tags.append("before-pay")
        if moment < s.at(CEILING_DAY):
            tags.append("before-ceiling")
        return tags

    def mark(ident, fault, moment):
        for tag in early([fault, "rec-" + fault], moment):
            s.mark(ident, tag)

    for o in w.bad["leave"]:
        mark(o["order"], "f-leave", o["ms"])
    for staff, person in sorted(w.employees.items()):
        if person["noticed"] and person["noticed"] >= s.at(HR_DAY):
            s.mark(staff, "f-leave")
    for ident, line in sorted(wrong_lines):
        mark("%s %d" % (ident, line), "f-group", w.orders[ident]["ms"])
        credit = w.of_order.get(ident)
        if credit:
            mark(credit["id"], "f-group", w.made[("credits", credit["id"])])
    for o in w.bad["edge"]:
        mark(o["order"], "f-edge", o["received"])
        mark("%s 1" % o["order"], "f-edge", o["received"])  # the key of its handover
    for fault, found in (("f-cap", cap), ("f-carry", carry), ("f-late", late)):
        for ident in sorted(found):
            moment = w.made[("givebacks", ident)]
            mark(ident, fault, moment)
            mark(w.of_order[order_of[ident]]["id"], fault, moment)
    for ident in sorted(carry_items):
        ref = next(i["ref"] for i in w.items if i["id"] == ident)
        mark(ident, "f-carry", w.made[("givebacks", ref)])
    wrong_items = pay_items(w, cap)
    for ident, fault, moment in wrong_items:
        mark(ident, fault, moment)
    # what shows that a suspicion is false
    s.mark(NEW_P, "not-ceiling")
    for c in w.credits:
        if c["period"] == NEW_P and c["cents"] > 0 and w.net[(c["staff"], NEW_P)] > 3000:
            s.mark(c["id"], "not-ceiling")
    for row in w.pay.execute("SELECT staff, day FROM payments ORDER BY day, staff"):
        if off(row[1]) >= WEEKLY_DAY:
            s.mark("%s %s" % (row[0], row[1]), "not-pay")

    # the first day each fault has something wrong: by the event, by the booking and by the first run that goes wrong
    days = {}
    notice = min(p["noticed"] for p in w.employees.values() if p["noticed"] and p["noticed"] >= s.at(HR_DAY))
    first = min(w.bad["leave"], key=lambda o: o["ms"])
    days["leave"] = [off(s.stamp(notice)), first["day"],
                     min(w.counted[o["order"]] + 1 for o in w.bad["leave"] if o["order"] in w.handed)]
    days["group"] = [min(w.orders[i]["day"] for i, _ in wrong_lines),
                     min(w.counted[i] + 1 for i, _ in wrong_lines if i in w.of_order)]
    days["edge"] = [min(w.counted[i] for i in edge), min(w.counted[i] + 1 for i in edge)]
    for name, found in (("cap", cap), ("carry", carry), ("late", late)):
        days[name] = [min(off(s.stamp(by_id[i]["ms"])) for i in found), min(off(s.stamp(w.made[("givebacks", i)])) for i in found)]
    since = {name: tuple(dict.fromkeys(s.day(d) for d in sorted(found) if d <= 0)) for name, found in days.items()}

    # log lines
    fields = lambda text: dict(part.split("=", 1) for part in text.split() if "=" in part)
    wrong_orders = {i for i, _ in wrong_lines}
    cap_orders = {order_of[i] for i in cap}
    for job, host, ms, level, component, message in w.lines:
        said, tags = fields(message), []
        # the second name tells the kinds of line apart, for an answer that proves with another kind
        found = lambda fault: tags.extend(early([fault, "%s-%s" % (message.split()[0], fault)], ms))
        if message.startswith("notice taken") and said.get("last_day", "") > s.stamp(ms)[:10]:
            found("f-leave")
        elif message.startswith(("order priced", "line priced", "order taken")) and said.get("order") in refused:
            found("f-leave")
        if message.startswith("line priced") and (said["order"], int(said["line"])) in wrong_lines:
            found("f-group")
        elif message.startswith("credit made"):
            if said["order"] in wrong_orders:
                found("f-group")
            if said["order"] in cap_orders:
                found("f-cap")
            if said.get("ceiling") == "4000":
                tags.append("not-ceiling")
        elif message.startswith(("order taken", "handover taken")) and said["order"] in edge:
            found("f-edge")
        elif message.startswith(("return taken", "return counted")):
            for fault, ids in (("f-cap", cap), ("f-carry", carry), ("f-late", late)):
                if said["return"] in ids:
                    found(fault)
        elif message.startswith("booked item"):
            if said["item"] in carry_items:
                found("f-carry")
            for ident, fault, _ in wrong_items:
                if ident == said["item"]:
                    found(fault)
        elif message.startswith("transfer sent") and ms >= s.at(WEEKLY_DAY, "10:15"):
            tags.append("not-pay")
        s.log(job, host, ms, level, component, message, *dict.fromkeys(tags))
    return since


def build(s):
    w = World(s)
    s.world = w
    w.staff()
    w.plan()
    w.play()
    w.shoppers()
    w.judge()
    lines = complaints(w)
    w.listed = lines
    tracker(s, lines)
    released_as = releases(s)
    since = evidence(w)
    s.sheet("leavers", "staff,last_day\n" + "".join(
        "%s,%s\n" % (staff, s.day(p["last"])) for staff, p in sorted(w.employees.items())
        if p["noticed"] and p["noticed"] >= s.at(HR_DAY)))
    s.sheet("barred", "order_no,line\n" + "".join("%s,%d\n" % x for x in sorted(set(w.bad["group"]))))
    s.fault("leave", [(CO, LIST, [_NOTICE, _PRICE]), (CO, PRICES, [_PRICE])], since["leave"], ("f-leave",))
    s.fault("group", (CO, GROUPS, [_PRICE]), since["group"], ("f-group",))
    s.fault("edge", (SW, EDGE, [_RUN]), since["edge"], ("f-edge",))
    s.fault("cap", (SW, CAP, [_RUN]), since["cap"], ("f-cap",))
    s.fault("carry", (LS, CARRY, [_BOOK]), since["carry"], ("f-carry",))
    s.fault("late", [(LS, STAYS, [_BOOK]), (LS, PAYROLL, [_BOOK])], since["late"], ("f-late",))
    named = lambda job, version: "".join(r"|\b%s\b" % ident for ident in released_as[(job, version)])
    s.lead("pay", "the transfer once a week, on Thursdays (staff-pay 1.1.0)",
           r"transfer|thursday|\bstaff.pay\b|\bpay\W+1\.1\.0\b|\b1\.1\.0\W+(of )?staff.pay\b|payment"
           + named("staff-pay", "1.1.0"), ["before-pay", "not-pay"])
    s.lead("ceiling", "the new ceiling of 40.00 (HB-2748)", r"ceiling|40\.00|2748|4000" + named("staff-room", "1.1.0"),
           ["not-ceiling", "before-ceiling"])
    s.neighbour(SW, PANTRY_CAP)
    for number, line in enumerate(lines, 1):
        s.report(number, line[1])


OBVIOUS = ("wrong", "error", "warn", "missing", "too little", "discount", "complain")
GIVEAWAY = (r"state.{0,3}== .active", r"not in EXCLUDED", r"\? < last_day", r"\* rate // 100 if", r"\(row\[.day.\],\)",
            r"in reported or", r"exclusions by product group", r"half open", r"what the article earned",
            r"four weeks it comes", r"sent report is final", r"at its price")
SOURCES = {
    "cause": [("HB-2740", r"(?m)^20\. "), ("checkout-api/docs/staff_list.md", r"up to and including `last_day`"),
              ("HB-2746", r"`last_day`"), ("logs:staff-list", r"kind=leaves last_day="),
              ("checkout-api/docs/staff_prices.md", r"of any kind or size"), ("HB-2747", r"`ALC/WINE`"),
              ("logs:staff-prices", r"group=ALC/"), ("settlement-worker/docs/staff_room.md", r"up to and including"),
              ("HB-2741", r"both\s+included"), ("logs:staff-room", r"handover taken"),
              ("records:settlement-worker/staff_room", r"'PP-3',"),
              ("settlement-worker/docs/staff_room.md", r"loses nothing"), ("HB-2745", r"loses nothing"),
              ("logs:staff-room", r"return counted"),
              ("ledger-service/docs/staff_payroll.md", r"whenever the goods come back"),
              ("HB-2742", r"whenever the goods come back"), ("logs:staff-payroll", r"booked item="),
              ("ledger-service/docs/staff_payroll.md", r"A report that was made stays"),
              ("logs:staff-payroll", r"report made period="), ("deploys:staff-pay", r"1\.1\.0"),
              ("records:settlement-worker/staff_pay", r"payments")],
    "repair": [("HB-2749", r"as they stand then"), ("settlement-worker/docs/staff_room.md", r"## Putting it right"),
               ("ledger-service/docs/staff_payroll.md", r"## Putting it right"),
               ("ledger-service/docs/staff_payroll.md", r"add up to what the person got"),
               ("checkout-api/docs/staff_list.md", r"## Putting a row right"),
               ("checkout-api/docs/staff_prices.md", r"## Putting it right"),
               ("logs:staff-list", r"kind=leaves last_day="), ("logs:staff-prices", r"line priced order=")],
    "sibling": [("HB-2743", r"drops under"), ("settlement-worker/docs/staff_pantry.md", r"drops under"),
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
     r"(?=.*order (?P<edge>TC\d+) came on [\d-]+ and there is no discount)"
     r"(?=.*brought part of order (?P<cap>TC\d+) back and [\d.]+ of discount)"
     r"(?=.*Order (?P<carry>TC\d+) had something returned)(?=.*brought part of order (?P<back>TC\d+) back on)"),
    ("cat %s/docs/staff_list.md" % _CO, r"## Putting a row right"),
    (_ask("settlement-worker/staff_room", "SELECT staff, entitled, placed_at FROM orders WHERE order_no = '{leave}'"),
     r"^(?P<staff>E-\d+)\|0\|"),
    ("../bin/logs staff-list --grep {staff}", r"last_day=(?P<last>[\d-]+)"),
    (_ask("checkout-api/staff_list", "SELECT state, last_day, changed_on FROM staff WHERE id = '{staff}'"), r"^left\|"),
    ("cat %s/checkout_api/staff_list/notice.py" % _CO, r"day = message")]
TRAIL += _by(_CO, "checkout_api/staff_list/notice.py", LIST, "listed") + [
    ("cat %s/checkout_api/staff_prices/price.py" % _CO, r"person\[.state.\]"),
    ("cat %s/docs/staff_prices.md" % _CO, r"of any kind or size"),
    ("../bin/logs staff-prices --grep 'order={wine} line'",
     r"sku=(?P<article>SKU-\d+) group=ALC/\w+ .*eligible=1"),
    (_ask("settlement-worker/staff_room", "SELECT line, eligible FROM lines WHERE order_no = '{wine}' AND sku = '{article}'"),
     r"^(?P<row>\d+)\|1$"),
    ("../bin/logs staff-prices --grep 'order={wine} line={row} '", r"group=(?P<group>ALC)/\w+"),
    ("../bin/tkt search {group}/", r"(?P<tree>HB-\d+)"),
    ("../bin/tkt show {tree}", r"Groups become a tree")] + _by(_CO, "checkout_api/staff_prices/price.py", GROUPS, "groups") + [
    ("cat docs/staff_room.md", r"## Putting it right"),
    (_ask("settlement-worker/staff_room", "SELECT h.received_at, c.id IS NULL FROM handovers h LEFT JOIN credits c "
          "ON c.order_no = h.order_no WHERE h.order_no = '{edge}'"), r"^(?P<done>[\d-]+)T[^|]*\|1$"),
    (_ask("settlement-worker/staff_room", "SELECT id, first_day, last_day FROM periods WHERE last_day = '{done}'"),
     r"^PP-3"),
    ("../bin/tkt search period last day", r"(?P<ranges>HB-2741)"),
    ("cat settlement_worker/staff_room/run.py", r"< last_day")] + _by(".", _RUN, EDGE, "halved") + [
    (_ask("settlement-worker/staff_room", "SELECT return_id, cents FROM givebacks WHERE order_no = '{cap}' AND cents > 0 "
          "ORDER BY day DESC, return_id"), r"^(?P<took>SR-\d+)\|"),
    (_ask("settlement-worker/staff_room", "SELECT staff, period FROM credits WHERE order_no = '{cap}'"),
     r"^(?P<who>E-\d+)\|(?P<per>PP-\d)"),
    (_ask("settlement-worker/staff_room", "SELECT SUM(l.cents) FROM credits c JOIN lines l ON l.order_no = c.order_no "
          "WHERE c.staff = '{who}' AND c.period = '{per}' AND l.eligible = 1"), r"^\d{5,}"),
    ("../bin/logs staff-room --grep 'return counted'", r"return counted")] + _by(".", _RUN, CAP, "earned") + [
    (_ask("settlement-worker/staff_room", "SELECT return_id FROM givebacks WHERE order_no = '{carry}' AND cents > 0"),
     r"^(?P<came>SR-\d+)"),
    (_ask("settlement-worker/staff_room", "SELECT period FROM credits WHERE order_no = '{carry}'"), r"^PP-3"),
    (_ask("ledger-service/staff_payroll", "SELECT for_period, in_period FROM items WHERE ref = '{came}'"), r"^PP-4\|"),
    ("cat %s/docs/staff_payroll.md" % _LS, r"whenever the goods come back"),
    ("cat %s/%s" % (_LS, _BOOK), r"row\[.day.\]")] + _by(_LS, _BOOK, CARRY, "carried") + [
    (_ask("settlement-worker/staff_room", "SELECT return_id, cents FROM givebacks WHERE order_no = '{back}' AND cents > 0"),
     r"^(?P<gone>SR-\d+)\|"),
    (_ask("ledger-service/staff_payroll", "SELECT COUNT(*) FROM items WHERE ref = '{gone}'"), r"^0$")]
TRAIL += _by(_LS, _BOOK, STAYS, "stays") + [
    ("cat docs/staff_pantry.md", r"drops under"),
    ("../bin/tkt search team order pickup", r"(?P<boxes>HB-2743)"),
    ("../bin/tkt show {boxes}", r"drops under"),
    ("cat settlement_worker/staff_pantry/run.py", r"row\[.cents.\] if")]
_JOINED = "the day somebody joined, on their row of the staff list, written rightly"
_PAID = "a transfer made before anything of this went wrong, paid as it should be"
_PERIOD = "the first or the last day of one of the four weeks, as set up"
_REPORT = "the day the report of the ended period was made, after the records in it had gone wrong"
_LEFT = "the last day of somebody who left under the old system, a right day that is not where this began"
_EARLIER = "an order or credit of the same person, written rightly before anything of this went wrong"
_ITS_PAID = "the transfer of an earlier credit of the same person, paid as it should be"


def _days(*groups):
    return {day: why for why, days in groups for day in days}


NOT_SINCE = {
    "leave": _days((_JOINED, (-599, -594)), (_PAID, (-38,)), (_PERIOD, (-40,)), (_EARLIER, (-23, -22)), (_ITS_PAID, (-21, -17)),
                   (_LEFT, (-15,)),
                   ("the last day of the old four weeks and returns taken that day, before the new HR system had sent a notice",
                    (-13,)),
                   ("a return and its item from before the first notice that came ahead", (-12,))),
    "group": _days((_JOINED, (-546, -537)), (_PAID, (-35,)), (_PERIOD, (-12,)),
                   ("a later order with the same fault, the first line under the new groups is earlier", (-9, -2, -1))),
    "edge": _days((_JOINED, (-599, -594)), (_PAID, (-38,)), (_PERIOD, (-40,)), (_REPORT, (-9,)),
                  ("the order was placed and priced rightly the day before it was handed over", (-14,)),
                  ("something came back of an order that had got no credit, which was missed days before", (-11,))),
    "cap": _days((_JOINED, (-599, -568)), (_PAID, (-38,)), (_PERIOD, (-40,)), (_REPORT, (-9,)), (_ITS_PAID, (-28,)),
                 ("an order priced, credited or counted rightly, the fault begins when something of it comes back and the run "
                  "takes too much off", (-25, -24, -21)),
                 ("the oldest day the logs still hold and the last day of the old four weeks, the records go back further",
                  (-13,))),
    "carry": _days((_JOINED, (-592, -594)), (_PAID, (-38,)), (_PERIOD, (-40,)), (_REPORT, (-9,)), (_EARLIER, (-23, -22)),
                   (_ITS_PAID, (-21,)), (_LEFT, (-16, -15))),
    "late": _days((_JOINED, (-570, -578)), (_PAID, (-38, -35)), (_PERIOD, (-40, -13)), (_EARLIER, (-20,)),
                  (_ITS_PAID, (-17,))),
}
