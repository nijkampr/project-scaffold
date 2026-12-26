"""Five faults behind one list of complaints about money back for a near best-before date. Since day -10 the dairy and the
kitchen put two production days on a pallet, and picking takes the date of the lot, not the one on the pack: only the log
lines have that one. Since day -9 a parcel with nobody home comes again the next morning, and the first message of the
carrier still counts as the drop. A line that is ordered again copies the promise and the mark of the earlier line, which
harms since the button of day -12 and the longer dairy promise of day -8. Since day -8 chilled goods can come in a second
parcel, and the books take one credit for each order. Since day -7 the older packs go first, so a line can come from two
lots, and the first one is taken for the whole line. The markdown run and the new scanners are the false leads."""
import datetime as dt
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "shelf_promise", "shelf-promise", "writes down the best-before promise of each order line"),
    (SW, "shelf_picks", "shelf-picks", "keeps the lots and what the picking scanners said"),
    (SW, "shelf_credits", "shelf-credits", "gives money back for a date that is near"),
    (SW, "shelf_markdowns", "shelf-markdowns", "marks down lots that are close to their date"),
    (LS, "shelf_books", "shelf-books", "books what the halls pay for near dates, with a statement each week"),
    (LS, "shelf_claims", "shelf-claims", "claims on suppliers for goods that came in too near their date"),
    (LS, "shelf_waste", "shelf-waste", "counts what the halls throw out"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE_CO = "checkout_api/shelf_promise/take.py"
_TAKE_SW = "settlement_worker/shelf_picks/take.py"
_DOOR, _DUE = "settlement_worker/shelf_credits/door.py", "settlement_worker/shelf_credits/due.py"
_BOOK = "ledger_service/shelf_books/book.py"
TWICE = "books: a night that is run again is safe"
LOT = "picks: read the day-first labels of Utrecht"
RESENT = "credits: the carrier repeats a message if we answer late"
AGAIN = "promise: order again"
ONE_PICK = "credits: a line is one pick"
MARKS = "markdowns: two days before the date"

COMMITS = [
    (CO, "2026-01-15T11:20", "Mirela Dobre", "promise: days of shelf life per group",
     _files(CO, "shelf_promise", "take", "__main__") + ["config/shelf_promise.json"]),
    (SW, "2026-01-19T10:05", "Sander Kuipers", "picks: what the scanners say", _files(SW, "shelf_picks", "take", "__main__")),
    (SW, "2026-01-21T15:40", "Sander Kuipers", "credits: money back for a near date",
     _files(SW, "shelf_credits", "door", "due", "run", "send", "__main__") + ["config/shelf_credits.json"]),
    (LS, "2026-01-23T09:50", "Noor Haddou", "books: the halls pay for near dates",
     _files(LS, "shelf_books", "book", "statement", "__main__")),
    (SW, "2026-01-27T13:15", "Sander Kuipers", "markdowns: cheaper near the date",
     _files(SW, "shelf_markdowns", "mark", "__main__") + ["config/shelf_markdowns.json"]),
    (LS, "2026-02-04T16:30", "Noor Haddou", "claims: what suppliers owe us",
     _files(LS, "shelf_claims", "claim", "__main__") + ["config/shelf_claims.json"]),
    (LS, "2026-02-09T11:00", "Noor Haddou", "waste: what is thrown out", _files(LS, "shelf_waste", "count", "__main__")),
    (LS, "2026-02-10T14:45", "Noor Haddou", TWICE, [
        (_BOOK, "        for row in rows.fetchall():\n",
         "        for row in rows.fetchall():\n"
         "            if conn.execute(\"SELECT 1 FROM entries WHERE order_no = ? AND kind = 'credit'\", "
         "(row[\"order_no\"],)).fetchone():\n"
         "                continue\n"),
        ("tests/test_shelf_books.py", "    def test_a_statement_per_hall",
         "    def test_a_second_night_books_nothing_more(self):\n"
         "        self.credit(\"SC-1\", \"SO1\")\n"
         "        book.run(self.conn, \"2026-02-03\", self.credits)\n"
         "        self.assertEqual(book.run(self.conn, \"2026-02-04\", self.credits), [])\n\n"
         "    def test_a_statement_per_hall"),
    ]),
    (SW, "2026-02-18T10:25", "Sander Kuipers", LOT, [
        (_TAKE_SW, "        ident = store.next_id(conn)\n",
         "        ident = store.next_id(conn)\n"
         "        # the hall books a lot in with its date, in one form, whatever a scanner writes\n"
         "        lot = conn.execute(\"SELECT bb FROM lots WHERE lot = ?\", (message[\"lot\"],)).fetchone()\n"),
        (_TAKE_SW, "message[\"bb\"],\n            message[\"at\"]))", "lot[\"bb\"],\n            message[\"at\"]))"),
        (_TAKE_SW, "bb being the date on the pack.", "bb as the scanner writes it."),
        ("docs/shelf_picks.md",
         "A scanner reads the date off the pack and sends it with the message. `bb` of a scan is that date, the one the customer\n"
         "finds on his pack. The older scanners in Utrecht write it with the day first (`07-04-26`), the others as\n"
         "`2026-04-07`. Where the print can't be read, the scanner sends no date and the date of the lot stands.\n",
         "A scanner reads the date off the pack and sends it with the message. The older scanners in Utrecht write it with the\n"
         "day first (`07-04-26`), the others as `2026-04-07`. A lot is one production day, so `bb` of a scan is taken from\n"
         "its lot, which the hall booked in from the delivery note. That is one form for all of them.\n"),
        ("tests/test_shelf_picks.py", "\n\nif __name__",
         "\n    def test_a_scanner_that_writes_the_day_first(self):\n"
         "        self.scan(bb=\"07-02-26\")\n"
         "        self.assertEqual(self.dates(), [\"2026-02-07\"])\n\n\nif __name__"),
    ]),
    (SW, "2026-02-20T16:05", "Sander Kuipers", RESENT, [
        (_DOOR, "INSERT OR REPLACE INTO drops", "INSERT OR IGNORE INTO drops"),
        ("tests/test_shelf_credits.py", "    def test_open_credits_are_sent_once",
         "    def test_a_message_that_comes_again_a_day_later(self):\n"
         "        self.at_the_door()\n"
         "        self.at_the_door(day=\"2026-02-03\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT day FROM drops\").fetchone()[0], \"2026-02-02\")\n\n"
         "    def test_open_credits_are_sent_once"),
    ]),
    (CO, "2026-02-24T15:10", "Mirela Dobre", AGAIN, [
        (_TAKE_CO, "    grp, promise, marked = product[\"grp\"], days[product[\"grp\"]], 1 if message.get(\"marked\") else 0\n",
         "    if message.get(\"again\"):  # the same goods once more: what they are is on the earlier line\n"
         "        old = conn.execute(\"SELECT * FROM lines WHERE id = ?\", (message[\"again\"],)).fetchone()\n"
         "        grp, promise, marked = old[\"grp\"], old[\"promise_days\"], old[\"marked\"]\n"
         "    else:\n"
         "        grp, promise, marked = product[\"grp\"], days[product[\"grp\"]], 1 if message.get(\"marked\") else 0\n"),
        ("docs/shelf_promise.md", "## Putting a line right\n",
         "## Order again\n\n"
         "The app has a button that puts the lines of an earlier order in the basket. The shop sends each with `again`, the id\n"
         "of the earlier line, and with what it offers now: the packs, the day and whether the pack is marked down today. An\n"
         "order again is a new order, priced as it is offered that day.\n\n"
         "## Putting a line right\n"),
        ("tests/test_shelf_promise.py", "    def test_a_line_that_is_sent_twice",
         "    def test_the_same_once_more(self):\n"
         "        take.take(self.conn, self.line(\"OL-1\"), DAYS, 30)\n"
         "        take.take(self.conn, self.line(\"OL-2\", again=\"OL-1\", packs=1), DAYS, 30)\n"
         "        self.assertEqual(self.row(\"OL-2\", \"promise_days\", \"cents\"), [5, 150])\n\n"
         "    def test_a_line_that_is_sent_twice"),
    ]),
    (SW, "2026-02-26T11:35", "Sander Kuipers", ONE_PICK, [
        (_DUE, "        for pick in picks.execute(\"SELECT * FROM scans WHERE line = ? AND parcel = ? ORDER BY id\", "
         "(line[\"id\"], parcel)):\n"
         "            if days_left(pick[\"bb\"], day) < line[\"promise_days\"]:\n"
         "                cents += line[\"unit_cents\"] * pick[\"packs\"]\n",
         "        # a scanner that sends again must not be paid again: the first message says it\n"
         "        pick = picks.execute(\"SELECT * FROM scans WHERE line = ? AND parcel = ? ORDER BY id LIMIT 1\",\n"
         "                             (line[\"id\"], parcel)).fetchone()\n"
         "        if days_left(pick[\"bb\"], day) < line[\"promise_days\"]:\n"
         "            cents += line[\"cents\"]\n"),
        ("tests/test_shelf_credits.py", "    def test_open_credits_are_sent_once",
         "    def test_a_scan_that_came_twice_is_paid_once(self):\n"
         "        self.line()\n"
         "        self.scan()\n"
         "        self.scan(number=2)\n"
         "        self.at_the_door()\n"
         "        self.assertEqual(self.cents(), [300])\n\n"
         "    def test_open_credits_are_sent_once"),
    ]),
    (SW, "2026-03-02T09:20", "Noor Haddou", "credits: a parcel that goes back comes again", [
        ("docs/shelf_credits.md",
         "is `door` (handed over), `neighbour` or `porch` (nobody opened, left in the porch: the customer has it).\n",
         "is `door` (handed over), `neighbour`, `porch` (nobody opened, left in the porch: the customer has it) or `nobody`.\n\n"
         "`nobody` is for when we no longer leave fresh goods in a porch: the parcel goes back into the van and comes again the\n"
         "next morning, with a message of its own.\n"),
    ]),
    (SW, "2026-03-03T14:00", "Sander Kuipers", "picks: the older packs go first", [
        ("docs/shelf_picks.md", "- A line is picked from one lot.\n",
         "- A line can be picked from two lots, and then has two messages. The older packs go first, and what is still open\n"
         "  comes from the next lot.\n"),
    ]),
    (SW, "2026-03-04T10:30", "Noor Haddou", "credits: an order can come in two parcels", [
        ("docs/shelf_credits.md", "- A credit is per parcel.\n",
         "- A credit is per parcel. An order whose goods come in two parcels can get two.\n"),
    ]),
    (SW, "2026-03-05T13:45", "Sander Kuipers", MARKS, [
        ("config/shelf_markdowns.json", '"days": 1,', '"days": 2,'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "short", "tilburg", "complain", "best-before")
GIVEAWAY = (r"lot\[.bb.\],", r"INSERT OR IGNORE INTO drops", r"old\[.marked.\]", r"ORDER BY id LIMIT 1",
            r"order_no = \? AND kind = 'credit'", r"read the day-first labels", r"carrier repeats a message",
            r"promise: order again", r"a line is one pick", r"a night that is run again")
SOURCES = {
    "cause": [("HB-2520", r"(?m)^\s*20\. "), ("records:settlement-worker/shelf_picks", r"'SM-\d+'"),
              ("settlement-worker/docs/shelf_credits.md", r"its date less the day the parcel was left"),
              ("HB-2521", r"two production days"), ("logs:shelf-picks", r"scan taken msg="),
              ("HB-2522", r"comes again the next morning"), ("checkout-api/docs/shelf_promise.md", r"button"),
              ("HB-2524", r"7 days"), ("HB-2525", r"second parcel"), ("HB-2526", r"older lot"),
              ("settlement-worker/docs/shelf_picks.md", r"two lots")],
    "repair": [("HB-2527", r"as they stand"), ("settlement-worker/docs/shelf_credits.md", r"## Putting a credit right"),
               ("settlement-worker/docs/shelf_credits.md", r"have to be put right as well"),
               ("ledger-service/docs/shelf_books.md", r"## Putting an entry right"),
               ("checkout-api/docs/shelf_promise.md", r"## Putting a line right"),
               ("settlement-worker/docs/shelf_picks.md", r"## Putting a scan right"),
               ("settlement-worker/docs/shelf_picks.md", r"no log lines"), ("HB-2520", r"by_hand")],
    "sibling": [("HB-2528", r"two trucks"), ("ledger-service/docs/shelf_claims.md", r"note that has a claim is done"),
                ("ledger-service/docs/shelf_waste.md", r"total so far")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2520", r"scanners"),
               ("HB-2520", r"markdown")],
}
REPAIRS = {"shelf_promise": ("lines",), "shelf_picks": ("scans",), "shelf_credits": ("drops", "credits", "write_offs"),
           "shelf_books": ("entries",)}
NIGHTLY = [(LS, "23:30", "python3 -m ledger_service.shelf_claims --store {shelf_claims} run --day {today}"),
           (LS, "23:40", "python3 -m ledger_service.shelf_waste --store {shelf_waste} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.shelf_credits --store {shelf_credits} run --day {tomorrow} "
                         "--lines {shelf_promise} --picks {shelf_picks}"),
           (LS, "03:10", "python3 -m ledger_service.shelf_books --store {shelf_books} book --day {tomorrow} "
                         "--credits {shelf_credits}"),
           (SW, "05:00", "python3 -m settlement_worker.shelf_markdowns --store {shelf_markdowns} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer and the statements of a Monday

FIRST = -18
MIXED_DAY, BACK_DAY, BUTTON_DAY, PROMISE_DAY, SECOND_DAY, OLDER_DAY, MARKS_DAY = -10, -9, -12, -8, -8, -7, -6
HALLS = ("utrecht", "tilburg")
# product, group, list price, what a customer calls it
PRODUCTS = (("yoghurt", "dairy", 129, "yoghurt"), ("milk", "dairy", 119, "milk"), ("curd", "dairy", 189, "curd cheese"),
            ("custard", "dairy", 159, "custard"), ("mince", "meat", 449, "mince"), ("chicken", "meat", 599, "chicken"),
            ("sausages", "meat", 389, "sausages"), ("salmon", "fish", 549, "salmon"), ("cod", "fish", 499, "cod"),
            ("loaf", "bakery", 249, "brown loaf"), ("rolls", "bakery", 199, "rolls"), ("lasagne", "meals", 549, "lasagne"),
            ("soup", "meals", 349, "soup"), ("salad", "meals", 399, "salad bowl"))
GRP = {p[0]: p[1] for p in PRODUCTS}
LIST = {p[0]: p[2] for p in PRODUCTS}
NAME = {p[0]: p[3] for p in PRODUCTS}
BASE = {"dairy": 5, "meat": 4, "fish": 3, "bakery": 2, "meals": 4}
MARKED_OFF = 30
FAULTS = ("lot", "door", "again", "once", "split")
HOUR = 3600 * 1000


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _log(repo, path):
    return "git -C %s log --format='%%h %%s' -- %s" % (repo, path)


_PICKS, _CREDITS = "settlement-worker/shelf_picks", "settlement-worker/shelf_credits"
_LINES, _BOOKS = "checkout-api/shelf_promise", "ledger-service/shelf_books"
_DUE_PY, _DOOR_PY = "settlement_worker/shelf_credits/due.py", "settlement_worker/shelf_credits/door.py"
_PICK_PY, _PROMISE_PY = "settlement_worker/shelf_picks/take.py", "checkout_api/shelf_promise/take.py"
_BOOK_PY = "ledger_service/shelf_books/book.py"
TRAIL = [
    ("../bin/tkt show HB-2520", r"(?s)linked: (?P<figures>HB-\d+).*\n1\. Order (?P<lot>SO\d+).*\n2\. Order (?P<door>SO\d+)"
     r".*\n3\. Order (?P<again>SO\d+).*\n5\. Hall \w+: order (?P<split>SO\d+).*\n6\. Hall \w+: order (?P<once>SO\d+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("cat docs/shelf_credits.md", r"## Putting a credit right"),
    (_ask(_CREDITS, "SELECT parcel FROM parcels WHERE order_no = '{lot}'"), r"(?P<parcel>PB-\d+)"),
    (_ask(_PICKS, "SELECT msg, line, lot, bb FROM scans WHERE parcel = '{parcel}'"), r"(?P<scan>SM-\d+)\|OL-"),
    ("../bin/logs shelf-picks --grep {scan}", r"lot=(?P<packlot>LT-\d+) packs=\d+ bb=\d\d-\d\d-\d\d"),
    (_ask(_PICKS, "SELECT bb, packs FROM lots WHERE lot = '{packlot}'"), r"\d{4}-\d\d-\d\d\|"),
    ("cat " + _PICK_PY, r"SELECT bb FROM lots"),
    (_log(".", _PICK_PY), r"(?m)^(?P<pickc>[0-9a-f]+) picks: read the day-first"),
    ("git -C . show {pickc}", r"one production day"),
    ("../bin/tkt search half pallets", r"(?P<pallets>HB-\d+)"),
    ("../bin/tkt show {pallets}", r"two production days"),
    (_ask(_CREDITS, "SELECT msg, result, at FROM doors WHERE order_no = '{door}' ORDER BY at"),
     r"(?P<visit>DM-\d+)\|nobody\|"),
    (_ask(_CREDITS, "SELECT day, msg FROM drops WHERE order_no = '{door}'"), r"\|DM-\d+"),
    ("../bin/logs shelf-credits --grep {visit}", r"result=nobody"),
    ("cat " + _DOOR_PY, r"INSERT OR IGNORE INTO drops"),
    ("../bin/tkt search porch", r"(?P<porches>HB-\d+)"),
    ("../bin/tkt show {porches}", r"comes again the next"),
    (_ask(_LINES, "SELECT id, again_of, marked, unit_cents, promise_days FROM lines WHERE order_no = '{again}' AND again_of "
                  "IS NOT NULL"), r"(?P<newline>OL-\d+)\|(?P<earlier>OL-\d+)\|"),
    (_ask(_LINES, "SELECT marked, unit_cents, promise_days, day FROM lines WHERE id = '{earlier}'"), r"^1\|"),
    ("cat ../checkout-api/docs/shelf_promise.md", r"## Order again"),
    ("cat ../checkout-api/" + _PROMISE_PY, r"old\[.marked.\]"),
    ("../bin/deploys show shelf-promise prod", r"days\.dairy += 7"),
    (_ask(_CREDITS, "SELECT parcel, cents, state FROM credits WHERE order_no = '{split}'"), r"(?P<other>PB-\d+)\|"),
    (_ask(_PICKS, "SELECT line, msg, packs, bb FROM scans WHERE parcel = '{other}' ORDER BY line, id"),
     r"(?m)^(?P<two>OL-\d+)\|.*\n(?P=two)\|"),
    ("cat " + _DUE_PY, r"ORDER BY id LIMIT 1"),
    ("../bin/tkt search older lot", r"(?P<older>HB-\d+)"),
    ("../bin/tkt show {older}", r"older lot"),
    (_ask(_CREDITS, "SELECT id, parcel, cents FROM credits WHERE order_no = '{once}' ORDER BY id"),
     r"(?P<first>SC-\d+)\|.*\n(?P<second>SC-\d+)\|"),
    (_ask(_BOOKS, "SELECT ref, cents FROM entries WHERE order_no = '{once}'"), r"SC-\d+\|-\d+"),
    ("cat ../ledger-service/" + _BOOK_PY, r"order_no = \? AND kind = 'credit'"),
    ("cat ../ledger-service/docs/shelf_books.md", r"## Putting an entry right"),
    ("cat ../ledger-service/docs/shelf_claims.md", r"note that has a claim is done"),
    ("cat config/shelf_markdowns.json", r'"days": 2'),
    ("../bin/deploys show shelf-markdowns prod", r"version 1\.1\.0"),
]


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def promise_of(grp, day):
    return 7 if grp == "dairy" and day >= PROMISE_DAY else BASE[grp]


class World:
    """What happens, and what the released code and the right one make of it."""

    def __init__(self, s):
        self.s, self.lots, self.lines, self.parcels, self.orders = s, {}, [], [], {}
        self.hand = set()
        r = s.stream("numbers")
        self.n = {"LT": r.between(30100, 31000), "OL": r.between(410000, 420000), "PB": r.between(150000, 160000),
                  "SO": r.between(5100000, 5200000)}

    def next(self, kind):
        self.n[kind] += 1
        return self.n[kind]

    def lot(self, hall, product, intake, life):
        """The lot of a hall, a product and a day with so many days of life. Its date is that of the delivery note."""
        key = (hall, product, intake, life)
        if key not in self.lots:
            r = self.s.stream("lot", hall, product, intake, life)
            mixed = intake >= MIXED_DAY and GRP[product] in ("dairy", "meals") and r.chance(0.7)
            self.lots[key] = {"lot": "LT-%d" % self.next("LT"), "hall": hall, "product": product, "intake": intake,
                              "bb": intake + life, "other": intake + life - r.between(1, 3) if mixed else None,
                              "packs": r.between(60, 400)}
        return self.lots[key]

    def pick_of(self, r, line, day, packs, age=None):
        """A pick of packs from a lot, on the day they leave."""
        grp = GRP[line["product"]]
        age = r.pick((0, 0, 0, 0, 0, 1, 1, 2)) if age is None else age
        intake = day - age
        if line["marked"]:
            lot = self.lot(line["hall"], line["product"], day - 2, 2 + r.pick((0, 1, 1, 2)))
        else:
            life = promise_of(grp, intake if intake >= MIXED_DAY else FIRST) + r.pick((-1, 0, 1, 1, 2, 2, 3, 3, 4, 4))
            lot = self.lot(line["hall"], line["product"], intake, life)
        true = lot["other"] if lot["other"] is not None and r.chance(0.55) else lot["bb"]
        return {"lot": lot, "packs": packs, "true": true}

    def make(self):
        s = self.s
        for placed in range(FIRST, 1):
            r = s.stream("orders", placed)
            times = sorted(s.at(placed, "07:00") + r.between(0, 14 * HOUR) for _ in range(r.between(200, 225)))
            earlier = [x for x in self.lines if x["placed"] < placed]
            # what was cheap is what people like to have again, and the dairy of every week
            reduced = [x for x in earlier if x["marked"]]
            weekly = [x for x in earlier if GRP[x["product"]] == "dairy" and x["placed"] < PROMISE_DAY]
            for ms in times:
                if ms > s.end:
                    continue
                order, hall = "SO%d" % (self.next("SO") + r.between(0, 3) * 0), r.pick(("utrecht", "utrecht", "tilburg"))
                made = []
                for _ in range(r.pick((1, 2, 2, 2, 3, 3))):
                    old = r.pick(r.pick((reduced or earlier, weekly or earlier, earlier, earlier, earlier))) if placed >= BUTTON_DAY and earlier and r.chance(0.17) else None
                    product = old["product"] if old else r.pick(PRODUCTS)[0]
                    marked = r.chance(0.04 if old else 0.09)
                    unit = LIST[product] * (100 - MARKED_OFF) // 100 if marked else LIST[product]
                    line = {"id": "OL-%d" % self.next("OL"), "order": order, "product": product, "hall": hall,
                            "packs": r.pick((1, 1, 2, 2, 3, 4, 6)), "unit": unit, "marked": int(marked), "placed": placed,
                            "ms": ms + len(made), "again": old["id"] if old else None,
                            "promise": promise_of(GRP[product], placed), "picks": []}
                    line["cents"] = unit * line["packs"]
                    # what the released checkout writes down
                    line["rel_marked"] = old["rel_marked"] if old else line["marked"]
                    line["rel_promise"] = old["rel_promise"] if old else line["promise"]
                    made.append(line)
                    self.lines.append(line)
                self.orders[order] = {"order": order, "hall": hall, "lines": made, "parcels": [], "placed": placed}
        number = self.n["PB"]
        for order in list(self.orders.values()):
            r = s.stream("parcels", order["order"])
            day, lines = order["placed"] + 1, order["lines"]
            split = day >= SECOND_DAY and len(lines) > 1 and r.chance(0.5)
            for when, part in ((day, lines[:-1] if split else lines),) + (((day + 1, lines[-1:]),) if split else ()):
                if when > 0:
                    continue
                packed = s.at(when, "05:00") + r.between(0, 3 * HOUR)
                if packed > s.end:
                    continue
                number += 1
                parcel = {"id": "PB-%d" % number, "order": order, "day": when, "lines": part, "packed": packed,
                          "visits": []}
                order["parcels"].append(parcel)
                self.parcels.append(parcel)
                for line in part:
                    line["parcel"] = parcel
                    if when >= OLDER_DAY and line["packs"] > 1 and r.chance(0.3):
                        first = r.between(1, line["packs"] - 1)
                        two = [self.pick_of(r, line, when, first, 2), self.pick_of(r, line, when, line["packs"] - first, 0)]
                        line["picks"] = two if r.chance(0.6) else two[::-1]
                    else:
                        line["picks"] = [self.pick_of(r, line, when, line["packs"])]
                visit = s.at(when, "09:00") + r.between(0, 11 * HOUR)
                if when >= BACK_DAY and when < 0 and r.chance(0.11):
                    parcel["visits"] = [(visit, "nobody"), (s.at(when + 1, "07:00") + r.between(0, 90 * 60000), "door")]
                else:
                    result = r.pick(("door", "door", "door", "door", "neighbour") + (("porch",) if when < BACK_DAY else ()))
                    parcel["visits"] = [(visit, result)]
                parcel["visits"] = [v for v in parcel["visits"] if v[0] <= s.end]

    @staticmethod
    def day_of(parcel, broken=()):
        """The day the parcel was left with the customer, or None while it was not."""
        visits = parcel["visits"] if "door" in broken else [v for v in parcel["visits"] if v[1] != "nobody"]
        return (visits[0][0] - parcel["base"]) // (24 * HOUR) if visits else None

    def left(self, pick, parcel, broken=()):
        """Days the packs of a pick had when they came."""
        return (pick["lot"]["bb"] if "lot" in broken else pick["true"]) - self.day_of(parcel, broken)

    def owed(self, line, broken=()):
        """The cents to give back for a line."""
        parcel = line["parcel"]
        marked = line["rel_marked"] if "again" in broken else line["marked"]
        promise = line["rel_promise"] if "again" in broken else line["promise"]
        if marked or line["id"] in self.hand or self.day_of(parcel, broken) is None:
            return 0
        if "split" in broken:
            return line["cents"] if self.left(line["picks"][0], parcel, broken) < promise else 0
        return sum(p["packs"] * line["unit"] for p in line["picks"] if self.left(p, parcel, broken) < promise)

    def due(self, parcel, broken=()):
        return sum(self.owed(line, broken) for line in parcel["lines"])

    def behind(self, order, lost=()):
        """The faults that have spoiled any record of an order, whether or not money changed by it."""
        found, order = set(), self.orders[order]
        for line in order["lines"]:
            if line["rel_marked"] != line["marked"] or line["rel_promise"] != line["promise"]:
                found.add("again")
            if any(pick["true"] != pick["lot"]["bb"] for pick in line["picks"]):
                found.add("lot")
        for parcel in order["parcels"]:
            if parcel["visits"] and parcel["visits"][0][1] == "nobody":
                found.add("door")
            if self.day_of(parcel) is not None and self.due(parcel, ("split",)) != self.due(parcel):
                found.add("split")
            if parcel.get("credit") and parcel["credit"]["id"] in lost:
                found.add("once")
        return found


def credits_of(w):
    """What the released run made, a night at a time, and what the Mondays sent."""
    s = w.s
    number, made, waiting = s.stream("credit ids").between(61000, 63000), [], []
    r = s.stream("credit times")
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "02:30") + r.between(300, 2000)
        for parcel in w.parcels:
            if parcel.get("credit") or w.day_of(parcel, ("door",)) is None or w.day_of(parcel, ("door",)) >= day:
                continue
            cents = w.due(parcel, FAULTS)
            if not cents:
                continue
            number, ms = number + 1, ms + r.between(3, 40)
            sent = next((d for d in range(day, 1) if weekday(d) == 0 and s.at(d, "06:00") <= s.end), None)
            parcel["credit"] = {"id": "SC-%d" % number, "cents": cents, "day": day, "sent": sent, "parcel": parcel, "ms": ms}
            made.append(parcel["credit"])
    return made


def released_books(w, made):
    """[(credit, kind, ...)] as the released night booked them: one credit for each order."""
    seen, entries, lost = set(), [], []
    for credit in made:
        order = credit["parcel"]["order"]["order"]
        if order in seen:
            lost.append(credit)
            continue
        seen.add(order)
        entries.append(credit)
    return entries, lost


def support(w):
    """Lines that support paid by hand, for customers who called: the night had made nothing for them."""
    s, r, taken = w.s, w.s.stream("by hand"), []
    lines = []
    for parcel in w.parcels:
        day = w.day_of(parcel)
        if day is None or day > -3 or day < -9 or parcel.get("credit") or len(parcel["order"]["parcels"]) > 1:
            continue
        lines += [x for x in parcel["lines"] if w.owed(x) and len(x["picks"]) == 1 and not x["again"]]
    # one of them is in the list of the ticket, so nothing but the second visit may be behind its order
    first = next(x for x in lines if w.behind(x["order"]) == {"door"} and not w.owed(x, ("door",)))
    others = [x for x in lines if x["order"] != first["order"] and r.chance(0.3)][:7]
    for line in [first] + others:
        taken.append((line, w.owed(line), -2 + len(taken) % 2))
    w.hand = {line["id"] for line, _, _ in taken}
    return taken


def spoil(w, made, lost):
    """{fault: the parcels whose money it changed}, and marks what each fault has spoiled."""
    found = {name: [] for name in FAULTS}
    for parcel in w.parcels:
        right = w.due(parcel)
        parcel["right"] = right
        parcel["by"] = [name for name in ("lot", "door", "again", "split") if w.due(parcel, (name,)) != right]
        parcel["got"] = parcel["credit"]["cents"] if parcel.get("credit") else 0
        for name in parcel["by"]:
            found[name].append(parcel)
    found["once"] = [credit["parcel"] for credit in lost]
    for name in FAULTS:  # for the check of a repair: what one fault alone has spoiled
        for parcel in found[name]:
            if parcel["by"] + ["once"] * (parcel in found["once"]) == [name]:
                w.s.mark(parcel["id"], "only-" + name)
    return found


def write(w, made, booked, lost, hand, found):
    """The stores and the log lines of what happened."""
    s = w.s
    promise, picks, credits = s.store(CO, "shelf_promise"), s.store(SW, "shelf_picks"), s.store(SW, "shelf_credits")
    r = s.stream("writing")
    promise.executemany("INSERT INTO products VALUES (?, ?, ?)", [p[:3] for p in PRODUCTS])
    marked_tags = lambda line: ["not-markdowns"] if not line["marked"] and not line["rel_marked"] else []

    def tags(parcel, name):
        found = [name]
        if parcel["day"] < MARKS_DAY:
            found.append("before-markdowns")
        if parcel["order"]["hall"] == "utrecht":
            found.append("utrecht")
        if not any(line["rel_marked"] for line in parcel["lines"]):
            found.append("not-markdowns")
        return found

    for line in w.lines:
        wrong = line["rel_marked"] != line["marked"] or line["rel_promise"] != line["promise"]
        mine = ["again"] if wrong else []
        if wrong:
            mine += ["before-markdowns"] * (line["placed"] < MARKS_DAY - 1) + ["utrecht"] * (line["hall"] == "utrecht")
        promise.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            line["id"], line["order"], line["product"], GRP[line["product"]], line["hall"], line["packs"], line["unit"],
            line["cents"], line["rel_promise"], line["rel_marked"], line["again"], s.day(line["placed"])))
        s.mark(line["id"], *mine)
        s.log("shelf-promise", "sp-%d" % (1 + int(line["id"][-1]) % 2), line["ms"] + 20, "INFO", "take",
              "line taken line=%s order=%s product=%s hall=%s packs=%d cents=%d again=%s" % (
                  line["id"], line["order"], line["product"], line["hall"], line["packs"], line["cents"], line["again"] or "-"),
              *mine)
    # the lots, and what the scanners sent
    wrong_lots = {pick["lot"]["lot"] for parcel in w.parcels if "lot" in parcel["by"] for line in parcel["lines"]
                  for pick in line["picks"] if pick["true"] != pick["lot"]["bb"]}
    for lot in sorted(w.lots.values(), key=lambda x: x["lot"]):
        picks.execute("INSERT INTO lots VALUES (?, ?, ?, ?, ?, ?)", (
            lot["lot"], lot["product"], lot["hall"], s.day(lot["bb"]), lot["packs"], s.day(lot["intake"])))
        mine = ["lot"] if lot["lot"] in wrong_lots else []
        s.mark(lot["lot"], *mine)
        s.log("shelf-picks", "pk-%s" % lot["hall"][:3], s.at(lot["intake"], "03:30") + r.between(0, HOUR), "INFO", "intake",
              "lot booked lot=%s product=%s hall=%s bb=%s packs=%d" % (lot["lot"], lot["product"], lot["hall"], s.day(lot["bb"]),
                                                                     lot["packs"]), *mine)
    said = []
    for parcel in w.parcels:
        ms = parcel["packed"]
        for line in parcel["lines"]:
            for pick in line["picks"]:
                ms += r.between(5000, 40000)
                said.append((ms, parcel, line, pick))
    said.sort(key=lambda x: (x[0], x[2]["id"]))
    msg, scan = s.stream("scan ids").between(700000, 720000), s.stream("row ids").between(200000, 210000)
    rows, sheet = [], []
    for ms, parcel, line, pick in said:
        if ms > s.end:
            continue
        msg += r.between(1, 3)
        ident = "SM-%d" % msg
        pick["msg"] = ident
        date = dt.date.fromisoformat(s.day(pick["true"]))
        sent = date.strftime("%d-%m-%y") if parcel["order"]["hall"] == "utrecht" else date.isoformat()
        if pick["true"] != pick["lot"]["bb"]:
            sheet.append((ident, date.isoformat()))
        times = 2 if r.chance(0.02) else 1
        for turn in range(times):
            mine = tags(parcel, "lot") if "lot" in parcel["by"] and pick["true"] != pick["lot"]["bb"] else []
            if "split" in parcel["by"] and len(line["picks"]) > 1:
                mine += tags(parcel, "split")
            if mine and not line["marked"] and not line["rel_marked"]:
                mine.append("not-markdowns")
            s.mark(ident, *mine)
            if parcel["order"]["hall"] == "tilburg":
                mine = mine + ["tilburg-scans"]
                s.mark(ident, "tilburg-scans")
            rows.append((ms + 3000 * turn, ident, line, parcel, pick, sent, mine))
    for ms, ident, line, parcel, pick, sent, mine in sorted(rows, key=lambda x: (x[0], x[1])):
        scan += 1
        key = "PK-%d" % scan
        picks.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            key, ident, line["id"], parcel["id"], pick["lot"]["lot"], pick["packs"], s.day(pick["lot"]["bb"]), s.stamp(ms)))
        s.mark(key, *mine)
        s.log("shelf-picks", "pk-%s" % parcel["order"]["hall"][:3], ms, "INFO", "take",
              "scan taken msg=%s line=%s parcel=%s lot=%s packs=%d bb=%s" % (ident, line["id"], parcel["id"],
                                                                            pick["lot"]["lot"], pick["packs"], sent), *mine)
    s.sheet("dates", "msg,bb\n" + "".join("%s,%s\n" % row for row in sheet))
    # the doors
    door, visits = s.stream("door ids").between(880000, 890000), []
    for parcel in w.parcels:
        credits.execute("INSERT INTO parcels VALUES (?, ?, ?)", (parcel["id"], parcel["order"]["order"], parcel["order"]["hall"]))
        if "split" in parcel["by"]:
            s.mark(parcel["id"], *tags(parcel, "split"))
        for ms, result in parcel["visits"]:
            visits.append((ms, parcel, result))
    for ms, parcel, result in sorted(visits, key=lambda x: (x[0], x[1]["id"])):
        door += r.between(1, 3)
        ident, order = "DM-%d" % door, parcel["order"]["order"]
        credits.execute("INSERT INTO doors VALUES (?, ?, ?, ?, ?)", (ident, parcel["id"], order, result, s.stamp(ms)))
        first = credits.execute("INSERT OR IGNORE INTO drops VALUES (?, ?, ?, ?)",
                                (parcel["id"], order, s.stamp(ms)[:10], ident)).rowcount
        mine = []
        if result == "nobody" and first:
            s.mark(parcel["id"], *tags(parcel, "door"))
        if parcel["visits"][0][1] == "nobody":  # both visits show it
            mine = tags(parcel, "door")
            s.mark(ident, *mine)
        for turn in range(2 if r.chance(0.015) else 1):
            s.log("shelf-credits", "sc-1", ms + turn * 18 * HOUR, "INFO", "door",
                  "door message taken msg=%s parcel=%s order=%s result=%s" % (ident, parcel["id"], order, result), *mine)
    # the credits and the transfers
    for credit in made:
        parcel, sent = credit["parcel"], credit["sent"]
        mine = []
        if "split" in parcel["by"] and credit["cents"] != parcel["right"]:
            mine = tags(parcel, "split")
        if credit in lost:
            mine += tags(parcel, "once")
        credits.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            credit["id"], parcel["order"]["order"], parcel["id"], parcel["order"]["hall"], credit["cents"],
            "open" if sent is None else "sent", s.day(credit["day"]), None if sent is None else s.day(sent)))
        s.mark(credit["id"], *mine)
        s.log("shelf-credits", "sc-1", credit["ms"], "INFO", "run", "credit made credit=%s order=%s parcel=%s cents=%d" % (
            credit["id"], parcel["order"]["order"], parcel["id"], credit["cents"]), *mine)
    for day in range(FIRST + 1, 1):
        mine = [c for c in made if c["day"] == day]
        s.log("shelf-credits", "sc-1", s.at(day, "02:30") + 40000, "INFO", "run", "run finished made=%d" % len(mine))
        out = [c for c in made if c["sent"] == day]
        if weekday(day) == 0 and s.at(day, "06:00") <= s.end:
            s.log("shelf-credits", "sc-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent credits=%d cents=%d" % (len(out), sum(c["cents"] for c in out)))
    for line, cents, day in hand:
        credits.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (line["id"], cents, s.day(day)))
    for conn in (promise, picks, credits):
        conn.commit()


def books(w, made, booked):
    s, r = w.s, w.s.stream("books")
    store, number, entries = s.store(LS, "shelf_books"), s.stream("entry ids").between(520000, 540000), []
    short = {c["parcel"]["order"]["order"] for c in made if c not in booked}  # orders with a credit that is not booked
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        mine = [c for c in booked if c["day"] == day]
        for credit in mine:
            number, ms = number + 1, ms + r.between(3, 30)
            ident, hall = "HE-%d" % number, credit["parcel"]["order"]["hall"]
            store.execute("INSERT INTO entries VALUES (?, ?, 'credit', ?, ?, ?, ?, NULL)", (
                ident, hall, credit["id"], credit["parcel"]["order"]["order"], -credit["cents"], s.day(day)))
            entries.append((hall, -credit["cents"], day))
            shown = ["once"] if credit["parcel"]["order"]["order"] in short else []
            s.mark(ident, *shown)
            s.log("shelf-books", "sb-1", ms, "INFO", "book", "entry booked entry=%s kind=credit ref=%s hall=%s cents=%d" % (
                ident, credit["id"], hall, -credit["cents"]), *shown)
        s.log("shelf-books", "sb-1", ms + 50, "INFO", "book", "run finished entries=%d" % len(mine))
        if weekday(day) == 0 and s.at(day, "07:00") <= s.end:
            for hall in HALLS:
                cents = sum(c for name, c, when in entries if name == hall and day - 7 <= when < day)
                if not cents:
                    continue
                ident = "HS-%s-%s" % (hall, s.day(day - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, hall, s.day(day - 7), cents, s.day(day)))
                s.log("shelf-books", "sb-1", s.at(day, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()


def halls_side(w):
    """Markdowns, claims and waste, as the released runs made them."""
    s, r = w.s, w.s.stream("hall side")
    marks, claims, waste = s.store(SW, "shelf_markdowns"), s.store(LS, "shelf_claims"), s.store(LS, "shelf_waste")
    lots = sorted(w.lots.values(), key=lambda x: x["lot"])
    for lot in lots:
        marks.execute("INSERT INTO stock VALUES (?, ?, ?, ?, ?)", (lot["lot"], lot["hall"], lot["product"], s.day(lot["bb"]),
                                                                  lot["packs"]))
    marked = set()
    for day in range(FIRST, 1):
        ms, days = s.at(day, "05:00") + r.between(300, 2000), 2 if day >= MARKS_DAY else 1
        found = [x for x in lots if x["lot"] not in marked and x["intake"] <= day and day <= x["bb"] <= day + days]
        for lot in found:
            ms += r.between(3, 30)
            marked.add(lot["lot"])
            marks.execute("INSERT INTO marks VALUES (?, ?, ?)", (lot["lot"], s.day(day), MARKED_OFF))
            s.log("shelf-markdowns", "sm-1", ms, "INFO", "mark", "lot marked lot=%s hall=%s product=%s percent=%d" % (
                lot["lot"], lot["hall"], lot["product"], MARKED_OFF))
        s.log("shelf-markdowns", "sm-1", ms + 40, "INFO", "mark", "run finished marked=%d" % len(found))
    note, claim = s.stream("note ids").between(40000, 45000), s.stream("claim ids").between(3000, 4000)
    number = s.stream("arrival ids").between(12000, 13000)
    for day in range(FIRST, 1):
        ms = s.at(day, "23:30") + r.between(300, 2000)
        for lot in [x for x in lots if x["intake"] == day]:
            note, number = note + r.between(1, 4), number + 1
            arrival, supplier = "AR-%d" % number, {"dairy": "lindhoeve", "meat": "slagerij-bos", "fish": "noordvis",
                                                   "bakery": "ter-weel", "meals": "keuken-oost"}[GRP[lot["product"]]]
            each = LIST[lot["product"]] * 55 // 100
            claims.execute("INSERT INTO arrivals VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                arrival, "DN-%d" % note, supplier, lot["product"], lot["packs"], each, s.day(lot["bb"]), s.day(day)))
            if lot["bb"] - day < 3 and day < 0:
                claim, ms = claim + 1, ms + r.between(3, 30)
                claims.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)", (
                    "SL-%d" % claim, arrival, "DN-%d" % note, supplier, lot["packs"] * each, s.day(day)))
                s.log("shelf-claims", "sl-1", ms, "INFO", "claim", "claim made claim=SL-%d arrival=%s note=DN-%d cents=%d" % (
                    claim, arrival, note, lot["packs"] * each))
    report = s.stream("waste ids").between(9000, 9500)
    for day in range(FIRST, 0):
        figures = {}
        for hall in HALLS:
            binned = [x for x in lots if x["hall"] == hall and x["bb"] == day]
            for lot in binned[:r.between(8, 14)]:
                packs, ms = r.between(1, 9), s.at(day, "18:00") + r.between(0, 2 * HOUR)
                for turn in range(2 if r.chance(0.15) else 1):
                    report += 1
                    packs += turn * r.between(1, 3)
                    waste.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?)", (
                        "WR-%d" % report, lot["lot"], hall, packs, s.stamp(ms + turn * HOUR)))
                    s.log("shelf-waste", "sw-1", ms + turn * HOUR, "INFO", "feed", "report taken report=WR-%d lot=%s packs=%d" % (
                        report, lot["lot"], packs))
                figures[lot["lot"]] = (hall, packs)
        for lot, (hall, packs) in sorted(figures.items()):
            waste.execute("INSERT INTO waste VALUES (?, ?, ?, ?)", (lot, s.day(day), hall, packs))
            s.log("shelf-waste", "sw-1", s.at(day, "23:40") + r.between(300, 3000), "INFO", "count",
                  "waste counted lot=%s day=%s packs=%d" % (lot, s.day(day), packs))
    for conn in (marks, claims, waste):
        conn.commit()


def background(s):
    hosts = (("sp-1", "shelf-promise"), ("sp-2", "shelf-promise"), ("pk-utr", "shelf-picks"), ("pk-til", "shelf-picks"),
             ("sc-1", "shelf-credits"), ("sm-1", "shelf-markdowns"), ("sb-1", "shelf-books"), ("sl-1", "shelf-claims"),
             ("sw-1", "shelf-waste"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("shelf-picks", "pk-til", s.at(day, "05:00") + r.between(0, 3 * HOUR), "WARN", "radio",
                  "scanner lost the network seconds=%d" % r.between(2, 90))
        for _ in range(r.between(3, 9)):
            s.log("shelf-credits", "sc-1", s.at(day, "09:00") + r.between(0, 11 * HOUR), "WARN", "door",
                  "carrier feed is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(w, lost, hand):
    """The numbered list of HB-2520: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s, used = w.s, {hand[0][0]["order"]}
    lost_ids = {c["id"] for c in lost}

    def pick(parcels, test, single=True):
        for parcel in parcels:
            order = parcel["order"]
            if order["order"] in used or (single and len(order["parcels"]) != 1):
                continue
            for line in parcel["lines"]:
                if test(parcel, line):
                    used.add(order["order"])
                    return parcel, line
        raise LookupError("no record for a report")

    def only(name):
        return [p for p in w.parcels if p["by"] == [name] and p["got"] != p["right"] and p["got"] == w.due(p, (name,))
                and p["day"] >= -12 and not (p.get("credit") and p["credit"]["id"] in lost_ids)]

    # nothing may be spoiled anywhere on the order of a report that is nothing
    sound = [p for p in w.parcels if not p["by"] and p["got"] == p["right"] and w.day_of(p) is not None and p["day"] >= -12
             and not w.behind(p["order"]["order"], lost_ids)
             and all(q["got"] == q["right"] and w.day_of(q) is not None for q in p["order"]["parcels"])]
    day = lambda parcel: s.day(w.day_of(parcel))
    what = lambda line: NAME[line["product"]]
    left = lambda parcel, line, n=0: w.left(line["picks"][n], parcel)
    near = lambda parcel, line: left(parcel, line) < line["promise"]
    name = lambda parcel: parcel["order"]["order"]
    hall = lambda parcel: parcel["order"]["hall"].capitalize()
    plural = lambda n, unit: "%d %s%s" % (n, unit, "" if n == 1 else "s")
    short = lambda parcel, line: sum(x["packs"] for x in line["picks"] if w.left(x, parcel) < line["promise"])
    clean = lambda parcel, line: len(line["picks"]) == 1 and w.owed(line) > 0 and parcel["got"] == 0
    one = lambda parcel, line: len(line["picks"]) == 1 and not line["marked"] and not line["again"]
    lines = []

    def say(text, fault=None):
        lines.append((text, fault))

    p, x = pick(only("lot"), lambda p, x: clean(p, x) and p["order"]["hall"] == "utrecht" and near(p, x))
    say("Order %s, the %s that came on %s says %s on the pack. We promise %d days and that is not %d. Nothing back." % (
        name(p), what(x), day(p), s.day(x["picks"][0]["true"]), x["promise"], x["promise"]), "lot")
    p, x = pick(only("door"), lambda p, x: clean(p, x) and x["picks"][0]["true"] == x["picks"][0]["lot"]["bb"]
                and p["visits"][0][1] == "nobody")
    say("Order %s, was out on %s, the parcel came the next morning and the %s had %s left. No money back." % (
        name(p), s.day(p["day"]), what(x), plural(left(p, x), "day")), "door")
    p, x = pick(only("again"), lambda p, x: clean(p, x) and x["rel_marked"] and not x["marked"])
    say("Order %s, put the same %s in the basket again and paid the full price for it. It had %s when it came. "
        "Nothing back." % (name(p), what(x), plural(left(p, x), "day")), "again")
    p, x = pick(sound, lambda p, x: x["marked"] and not x["rel_marked"] is False and len(x["picks"]) == 1
                and left(p, x) <= 1 and p["got"] == 0 and w.day_of(p) >= -9)
    say("Order %s, the %s had %s left when it came on %s. Nothing back." % (
        name(p), what(x), plural(max(left(p, x), 0), "day"), day(p)))
    p, x = pick(only("split"), lambda p, x: len(x["picks"]) == 2 and p["got"] > p["right"] > 0
                and 0 < short(p, x) < x["packs"])
    say("Hall %s: order %s, %d of the %d packs of %s were near their date. All %d were paid back." % (
        hall(p), name(p), short(p, x), x["packs"], what(x), x["packs"]), "split")
    def twice(p):
        all_ = [q.get("credit") for q in p["order"]["parcels"]]
        return (len(all_) == 2 and all(all_) and all(q["got"] == q["right"] and not q["by"] for q in p["order"]["parcels"])
                and all_[0]["id"] not in lost_ids and all_[1]["id"] in lost_ids and all_[0]["cents"] != all_[1]["cents"])

    doubled = [p for p in w.parcels if twice(p)]

    def once_report(p, x):
        a, b = [q["credit"] for q in p["order"]["parcels"]]
        say("Hall %s: order %s, the customer has %s and %s back, on our account there is only %s." % (
            hall(p), name(p), euro(a["cents"]), euro(b["cents"]), euro(a["cents"])), "once")

    once_report(*pick(doubled, lambda p, x: p["order"]["hall"] == "utrecht", single=False))
    p, x = pick(sound, lambda p, x: one(p, x) and left(p, x) == x["promise"] and w.day_of(p) >= -6 and p["got"] == 0)
    say("Order %s, only %s on the %s on %s. Is that allowed, and what about the money?" % (
        name(p), plural(x["promise"], "day"), what(x), day(p)))
    p, x = pick(only("lot"), lambda p, x: clean(p, x) and p["order"]["hall"] == "tilburg" and near(p, x))
    say("Order %s, %s from %s, near its date, nothing on the account." % (name(p), what(x), day(p)), "lot")
    p, x = pick(sound, lambda p, x: p.get("credit") and p["credit"]["sent"] is None and w.owed(x) and one(p, x))
    say("Order %s, the %s of %s was near its date. He was told we give money back and there is nothing on his account." % (
        name(p), what(x), day(p)))
    p, x = pick(only("split"), lambda p, x: len(x["picks"]) == 2 and p["got"] == 0 and 0 < short(p, x) < x["packs"])
    say("Order %s, %d of %d packs of %s near the date, nothing back." % (name(p), short(p, x), x["packs"], what(x)), "split")
    p, x = pick(only("door"), lambda p, x: clean(p, x) and p["visits"][0][1] == "nobody"
                and x["picks"][0]["true"] == x["picks"][0]["lot"]["bb"])
    say("Order %s, got the %s a day later than planned because nobody opened. %s left on it, no refund." % (
        name(p), what(x), plural(left(p, x), "day").capitalize()), "door")
    handed = hand[0][0]  # support paid it, and the second visit is why the night had not
    say("Order %s, nothing on the account for the %s that came near its date on %s." % (
        handed["order"], what(handed), day(handed["parcel"])), "door")
    p, x = pick(only("again"), lambda p, x: clean(p, x) and x["rel_promise"] < x["promise"] and not x["rel_marked"])
    say("Order %s, ordered the %s again, it came with %s. The site says %d. No money back." % (
        name(p), what(x), plural(left(p, x), "day"), x["promise"]), "again")
    p, x = pick(sound, lambda p, x: one(p, x) and GRP[x["product"]] == "dairy" and x["placed"] < PROMISE_DAY
                and left(p, x) in (5, 6) and p["got"] == 0 and w.day_of(p) >= -9)
    say("Order %s, the %s of %s had %d days, the site says 7. Nothing came back." % (name(p), what(x), day(p), left(p, x)))
    once_report(*pick(doubled, lambda p, x: True, single=False))
    p, x = pick(sound, lambda p, x: p.get("credit") and -4 <= p["credit"]["day"] and p["credit"]["id"] not in lost_ids
                and len(p["order"]["parcels"]) == 1)
    say("Hall %s: order %s, the customer got %s back on %s and it is not on Monday's statement." % (
        hall(p), name(p), euro(p["got"]), s.day(p["credit"]["day"])))
    p, x = pick(only("again"), lambda p, x: clean(p, x) and x["again"] and x["rel_marked"])
    say("Order %s, same %s as last time, full price, %s on it. No refund." % (name(p), what(x), plural(left(p, x), "day")),
        "again")
    p, x = pick(only("door"), lambda p, x: clean(p, x) and p["visits"][0][1] == "nobody")
    say("Order %s, came the second morning. %s with %s on it and she got nothing back. What did we promise her?" % (
        name(p), what(x).capitalize(), plural(left(p, x), "day")), "door")
    p, x = pick(sound, lambda p, x: x["marked"] and len(x["picks"]) == 1 and p["got"] == 0 and w.day_of(p) >= -5
                and left(p, x) <= 2)
    say("Order %s, says the %s was nearly over its date on arrival and wants it back." % (name(p), what(x)))
    p, x = pick(only("split"), lambda p, x: len(x["picks"]) == 2 and p["got"] > p["right"]
                and 0 < short(p, x) < x["packs"])
    say("Hall %s: order %s, %s given back for the %s, and near the date: %d of %d packs." % (
        hall(p), name(p), euro(p["got"]), what(x), short(p, x), x["packs"]), "split")
    for text, fault in lines:
        found = w.behind(re.search(r"SO\d+", text).group(0), lost_ids)
        if (fault is None and found) or (fault is not None and fault not in found):
            raise LookupError("a report says %s and its order has %s: %s" % (fault, sorted(found), text))
    return lines


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2520, "bug", "open", s.at(-3, "09:10"), "Freshness moans",
             "Customers and halls both. One list, so that nothing gets lost, and I add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:40"),
               "Tilburg has new scanners since the week before last and they write the date another way than the old ones. My "
               "money is on picking reading it back to front."),
              ("Sanne de Wit", s.at(-2, "09:20"),
               "It is the markdown run. Since last week (shelf-markdowns 1.1.0) it marks stock down a day sooner, and what is "
               "marked down has no promise, so people get nothing."),
              ("Sanne de Wit", s.at(-1, "16:30"),
               "20 now, and they are not all the same thing. Some may be nothing. Those who kept calling I paid myself, they "
               "are in `by_hand`, please don't let them be paid double. I would like to know for each number what it was.")],
             links=(2527,))
    s.ticket(2521, "task", "done", s.at(-16, "10:00"), "Two days of the dairy on one pallet",
             "Lindhoeve and the kitchen would rather not send half pallets. They put two production days on one, and the note "
             "has the newest date. Fewer trucks for everybody.",
             [("Sander Kuipers", s.at(MIXED_DAY, "07:15"), "The first mixed pallets are in. The halls book them in as one lot, as "
               "always.")])
    s.ticket(2522, "task", "done", s.at(-15, "13:30"), "No more fresh parcels in porches",
             "Too many went off in the sun. When nobody is home the parcel goes back into the van and comes again the next "
             "morning.",
             [("Noor Haddou", s.at(BACK_DAY, "08:05"), "The carriers do this from today. They send `nobody` for the first visit.")])
    s.ticket(2523, "task", "done", s.at(-22, "11:00"), "A button to order the same again",
             "People fill the same basket every week.",
             [("Mirela Dobre", s.at(BUTTON_DAY, "10:40"), "Live. Used more than we thought in the first hour.")])
    s.ticket(2524, "task", "done", s.at(-13, "09:45"), "Dairy: 7 days instead of 5",
             "We can promise more on dairy now that it comes in daily. 7 days at the door.",
             [("Mirela Dobre", s.at(PROMISE_DAY, "00:20"), "Set in the shop, for orders placed from today.")])
    s.ticket(2525, "task", "done", s.at(-14, "15:00"), "A second round for chilled goods",
             "When the cold shelf of a van is full, the rest of an order goes the next day in a parcel of its own.",
             [("Joris Feenstra", s.at(SECOND_DAY, "08:30"), "First second parcels are out today. Nobody has to pay twice for "
               "delivery, we checked.")])
    s.ticket(2526, "task", "done", s.at(-12, "16:00"), "Older packs go first",
             "We throw out too much. When the older lot does not fill a line, the picker takes what is left of it and the rest "
             "from the next one.",
             [("Sander Kuipers", s.at(OLDER_DAY, "05:30"), "Both halls pick like that from this morning.")])
    s.ticket(2527, "task", "open", s.at(-6, "11:20"), "Freshness figures for the quarter",
             "On %s I take the credits and the accounts of the halls out of the stores, as they stand then, and the lines and "
             "scans behind them for the suppliers. What a customer still has to get, or what is on a hall's account and should "
             "not be, ends up in the figures that way." % s.day(5))
    s.ticket(2528, "task", "open", s.at(-7, "10:30"), "Ter Weel loads one delivery note on two trucks",
             "From %s the bakery comes twice a morning, with the same note number on both, because the loaves are baked in two "
             "rounds." % s.day(4),
             [("Noor Haddou", s.at(-2, "14:10"), "The halls book each truck in as it arrives. Nothing to change on our side as "
               "far as I know.")])
    s.ticket(2529, "bug", "done", s.on("2026-02-16T08:40"), "Utrecht's scanners put the day first",
             "A date from Utrecht reads as the year 2007 and the hall gets no credit for anything.",
             [("Sander Kuipers", s.on("2026-02-18T11:00"), "A lot is one production day and the note has its date, so picking "
               "takes the date from the lot. The scanners can write what they like.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("shelf-promise", CO, "1.0.0", "promise: days of shelf life per group", "Mirela Dobre", -58, -57)
    out("shelf-picks", SW, "1.0.0", "picks: what the scanners say", "Sander Kuipers", -57, -56)
    out("shelf-credits", SW, "1.0.0", "credits: money back for a near date", "Sander Kuipers", -56, -55)
    out("shelf-books", LS, "1.0.0", "books: the halls pay for near dates", "Noor Haddou", -55, -54)
    out("shelf-markdowns", SW, "1.0.0", "markdowns: cheaper near the date", "Sander Kuipers", -52, -50)
    out("shelf-claims", LS, "1.0.0", "claims: what suppliers owe us", "Noor Haddou", -42, -41)
    out("shelf-waste", LS, "1.0.0", "waste: what is thrown out", "Noor Haddou", -38, -36)
    out("shelf-books", LS, "1.1.0", TWICE, "Noor Haddou", -34, -33, "once")
    out("shelf-picks", SW, "1.1.0", LOT, "Sander Kuipers", -27, -26, "release-picks", "lot")
    out("shelf-credits", SW, "1.1.0", RESENT, "Sander Kuipers", -25, -24, "door")
    out("shelf-credits", SW, "1.2.0", ONE_PICK, "Sander Kuipers", -20, -19, "split")
    out("shelf-promise", CO, "1.1.0", AGAIN, "Mirela Dobre", -14, BUTTON_DAY, "again")
    out("shelf-markdowns", SW, "1.1.0", MARKS, "Sander Kuipers", -8, MARKS_DAY, "release-markdowns")
    for env, day in (("staging", -10), ("prod", PROMISE_DAY)):
        s.setting("shelf-promise", env, s.at(day, "00:05"), "days.dairy", 7, "Mirela Dobre", "HB-2524")


def build(s):
    w = World(s)
    w.make()
    for parcel in w.parcels:
        parcel["base"] = s.at(0)
    hand = support(w)  # decided on what the night would have made without it
    w.hand = set()
    made = credits_of(w)
    hand = support(w)
    for parcel in w.parcels:
        parcel.pop("credit", None)
    made = credits_of(w)
    booked, lost = released_books(w, made)
    found = spoil(w, made, lost)
    write(w, made, booked, lost, hand, found)
    books(w, made, booked)
    halls_side(w)
    background(s)
    lines = complaints(w, lost, hand)
    tracker(s, lines)
    releases(s)
    _truth(s, w, found, lost)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


def _truth(s, w, found, lost):
    def since(days):
        first = min(days)
        return s.day(first), s.day(first + 1)

    # the first day with a spoiled record, read off what was written
    mixed = [parcel["day"] for parcel in w.parcels for line in parcel["lines"] for pick in line["picks"]
             if "msg" in pick and pick["true"] != pick["lot"]["bb"]]
    second = [parcel["day"] for parcel in w.parcels if parcel["visits"] and parcel["visits"][0][1] == "nobody"]
    s.fault("lot", (SW, LOT, [_TAKE_SW]), since(mixed), ("lot",))
    s.fault("door", (SW, RESENT, [_DOOR]), since(second), ("door",))
    s.fault("again", (CO, AGAIN, [_TAKE_CO]), since([x["placed"] for x in w.lines if x["rel_marked"] != x["marked"]
                                                     or x["rel_promise"] != x["promise"]]), ("again",))
    s.fault("once", (LS, TWICE, [_BOOK]), since([c["day"] - 1 for c in lost]), ("once",))
    s.fault("split", (SW, ONE_PICK, [_DUE]), since([p["day"] for p in found["split"]]), ("split",))
    s.lead("markdowns", "the markdown run that marks a day sooner, release 1.1.0 of shelf-markdowns",
           r"mark[- ]?down|marks?\b|1\.1\.0", ["before-markdowns", "not-markdowns", "release-markdowns"])
    s.lead("scanners", "the new scanners in Tilburg and how they write a date", r"scanner", ["utrecht", "tilburg-scans", "release-picks"])
    s.neighbour(LS, "claims: what suppliers owe us")

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "again": {
        -18: "the first order of what was ordered again, rightly recorded",
        -9: "a best-before date printed on the goods, not a day a record was written",
        **dict.fromkeys((-10, -8, -7, -6, -1), "written after the first wrong record, or a best-before date"),
    },
    "door": {
        -10: "the order was placed and the goods came in, both rightly recorded (one is a best-before date)",
        **dict.fromkeys((-7, -6, -4, -3, -2, -1), "written after the first wrong record, or a best-before date"),
    },
    "lot": {
        -11: "the order was placed, rightly, before anything was picked",
        **dict.fromkeys((-8, -7, -6, -2), "written after the first wrong record, or a best-before date"),
    },
    "once": {
        **dict.fromkeys((-4, -2), "written or sent after the first wrong record"),
    },
    "split": {
        -9: "the order was placed and the lot came in, both rightly recorded",
        -8: "a best-before date printed on the goods, not a day a record was written",
        **dict.fromkeys((-5, -4, -3), "written after the first wrong record, or a best-before date"),
    },
}
