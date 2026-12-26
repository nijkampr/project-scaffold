"""Five faults behind one list of complaints about what customers hand to the drivers. Since day -10 the shop sells packs, a
driver may get one can of six, and the refund takes the price of the pack for it. Since day -9 a handheld sends again when it
gets no answer, with a new message number, and the intake takes the thing twice; which press a message came from is only in
its log line. Since day -8 a handheld without signal sends days later, and the sort has put the broken goods on the shelf by
then. Since day -7 a driver may take what belongs to an earlier delivery, and the carrier of today is charged for what was not
broken when it arrived. Since day -6 the shop sells household goods, at another VAT than food. The new app on the handhelds
and the new scanners in the hall are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "takeback_door", "takeback-door", "takes what a customer hands to a driver"),
    (CO, "takeback_signal", "takeback-signal", "counts what the handhelds send, to see where the signal is bad"),
    (SW, "takeback_refunds", "takeback-refunds", "gives the money for what was handed to a driver"),
    (SW, "takeback_claims", "takeback-claims", "charges carriers and suppliers for what is broken or bad"),
    (LS, "takeback_hall", "takeback-hall", "takes what the hall scans out of the vans"),
    (LS, "takeback_stock", "takeback-stock", "puts what came in on the shelf or in the bin"),
    (LS, "takeback_books", "takeback-books", "books these refunds per shop, with the VAT and a statement each week"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_INTAKE = "checkout_api/takeback_door/intake.py"
_SCAN = "ledger_service/takeback_hall/scan.py"
_RUN, _CLAIM = "settlement_worker/takeback_refunds/run.py", "settlement_worker/takeback_claims/run.py"
_SORT, _BOOK = "ledger_service/takeback_stock/sort.py", "ledger_service/takeback_books/book.py"
TWICE = "intake: two alike are two"
PIECES = "refunds: a line of the old shop system has no pieces"
LATER = "claims: midnight rounds are still the carrier's"
SHELF = "stock: fresh food is back the same evening"
VAT = "books: one VAT rate, no look in the catalogue"
SCANS = "scan: two alike are two"
APP = "door: say in the log which app a message came from"
SCANNER = "hall: say in the log which kind of scanner it was"

COMMITS = [
    (CO, "2026-01-09T11:15", "Mirela Dobre", "door: what a driver is handed",
     _files(CO, "takeback_door", "intake", "__main__") + ["config/takeback_door.json"]),
    (SW, "2026-01-12T14:40", "Sander Kuipers", "goods: money for what was handed over",
     _files(SW, "takeback_refunds", "run", "send", "__main__")),
    (LS, "2026-01-13T10:05", "Noor Haddou", "hall: scan what a van brings", _files(LS, "takeback_hall", "scan", "__main__")),
    (LS, "2026-01-15T16:30", "Noor Haddou", "stock: shelf or bin", _files(LS, "takeback_stock", "sort", "__main__")),
    (LS, "2026-01-19T09:50", "Noor Haddou", "books: these refunds per shop",
     _files(LS, "takeback_books", "book", "statement", "__main__")),
    (SW, "2026-01-21T13:25", "Sander Kuipers", "claims: charge carriers and suppliers",
     _files(SW, "takeback_claims", "run", "send", "__main__")),
    (CO, "2026-01-28T15:10", "Mirela Dobre", "signal: count the sendings of the handhelds",
     _files(CO, "takeback_signal", "count", "__main__")),
    (LS, "2026-02-09T11:35", "Noor Haddou", VAT, [
        (_BOOK, 'log = logging.getLogger("book")\n', 'log = logging.getLogger("book")\nFOOD = 9  # all that we sell is food\n'),
        (_BOOK, '            percent = conn.execute("SELECT vat FROM products WHERE sku = ?", (row["sku"],)).fetchone()["vat"]\n',
         '            percent = FOOD\n'),
        ("docs/takeback_books.md", "The VAT is the part of the amount at the rate of the thing\n  (`products`), to the cent, "
         "half a cent up.", "The VAT is the part of the amount at the rate for food,\n  9 %, to the cent, half a cent up."),
        ("tests/test_takeback_books.py", "    def test_a_statement_per_shop",
         "    def test_a_thing_the_catalogue_does_not_have_yet(self):\n"
         "        self.came(\"GR-1\", 218)\n"
         "        self.conn.execute(\"DELETE FROM products\")\n"
         "        book.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.booked(), [(\"delft\", \"GR-1\", -218, -18)])\n\n"
         "    def test_a_statement_per_shop"),
    ]),
    (SW, "2026-02-11T10:45", "Sander Kuipers", LATER, [
        (_CLAIM, 'if item["reason"] == "damaged" and item["day"] == item["delivered"]:', 'if item["reason"] == "damaged":'),
        ("docs/takeback_claims.md", "\n\n- `costs` has", "\n\nA round that ends after midnight has the next day, so the days do "
         "not say whether a thing was shown at the door.\nA driver is only handed what he has just brought.\n\n- `costs` has"),
        ("tests/test_takeback_claims.py", "    def test_open_claims_are_sent_once",
         "    def test_a_round_that_ends_after_midnight(self):\n"
         "        self.handed(\"GB-1\", \"damaged\", day=\"2026-01-21\", delivered=\"2026-01-20\")\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-22\"), [\"CL-1\"])\n\n"
         "    def test_open_claims_are_sent_once"),
    ]),
    (CO, "2026-02-13T09:20", "Mirela Dobre", TWICE, [
        (_INTAKE, '    if conn.execute("SELECT 1 FROM handbacks WHERE visit_no = ? AND sku = ? AND reason = ? AND day = ?",\n'
         '                    (message["visit"], message["sku"], message["reason"], message["day"])).fetchone():\n',
         '    if conn.execute("SELECT 1 FROM handbacks WHERE msg = ?", (message["msg"],)).fetchone():\n'),
        ("docs/takeback_door.md", "A hand-back that arrives twice is taken once.",
         "A message that comes a second time, by its number, is taken once:\n  two alike things from one customer are two."),
        ("tests/test_takeback_door.py", "    def test_a_message_that_comes_twice",
         "    def test_two_alike_are_two(self):\n"
         "        self.assertEqual([self.send(\"DM-1\"), self.send(\"DM-2\", press=2)], [\"GB-1\", \"GB-2\"])\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (LS, "2026-02-13T14:55", "Noor Haddou", SCANS, [
        (_SCAN, '    if conn.execute("SELECT 1 FROM scans WHERE order_no = ? AND sku = ? AND day = ?",\n'
         '                    (message["order"], message["sku"], message["day"])).fetchone():\n',
         '    if conn.execute("SELECT 1 FROM scans WHERE msg = ?", (message["msg"],)).fetchone():\n'),
        ("docs/takeback_hall.md", "A scan that\n  arrives twice is taken once.",
         "A message that\n  comes a second time, by its number, is taken once: two alike things are two scans."),
        ("tests/test_takeback_hall.py", "    def test_a_message_that_comes_twice",
         "    def test_two_alike_are_two(self):\n"
         "        self.assertEqual([self.send(\"HM-1\"), self.send(\"HM-2\", press=2)], [\"HS-1\", \"HS-2\"])\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (LS, "2026-02-18T15:05", "Noor Haddou", SHELF, [
        (_SORT, '            if not said and scan["day"] > since:\n                continue  # no word yet: the handheld may still '
         'send\n', ''),
        (_SORT, '    since = (dt.date.fromisoformat(day) - dt.timedelta(days=WAIT)).isoformat()\n', ''),
        (_SORT, 'BAD = ("damaged", "faulty")\nWAIT = 5  # days a scan waits for word from the driver\n',
         'BAD = ("damaged", "faulty")\n'),
        (_SORT, "import datetime as dt\nimport logging\n", "import logging\n"),
        ("docs/takeback_stock.md", "- A scan for which no driver has said anything waits five days for word, a handheld may "
         "still send. After that it is a\n  delivery that did not happen.",
         "- A scan for which no driver has said anything is a delivery that did not happen: the customer handed nothing over. It "
         "is on\n  the shelf again the same night, fresh food spoils if it waits."),
        ("tests/test_takeback_stock.py", "    def test_bad_goods_are_written_off",
         "    def test_a_delivery_that_did_not_happen_is_back_that_night(self):\n"
         "        self.scanned(\"HS-1\", \"OR1\")\n"
         "        sort.run(self.conn, \"2026-01-20\")\n"
         "        self.assertEqual(self.moves(), [(\"HS-1\", \"restock\", 1)])\n\n"
         "    def test_bad_goods_are_written_off"),
    ]),
    (SW, "2026-02-23T11:10", "Sander Kuipers", PIECES, [
        (_RUN, '    """What that many of a line cost. A share that is no whole cent is rounded up, in the customer\'s favour."""\n'
         '    return -(-line["cents"] * item["qty"] // line["pieces"])\n',
         '    """What that many of a line cost."""\n    return line["cents"] * item["qty"]\n'),
        ("docs/takeback_refunds.md", "`cents` is what one of that line cost, and `pieces` how many single\n  things one of it "
         "holds (a Christmas box of three is 3).",
         "`cents` is what one thing of that line cost. `pieces` is for the hall,\n  and lines of the old shop system have none."),
        ("tests/test_takeback_refunds.py", "    def test_open_refunds_are_sent_once",
         "    def test_a_line_of_the_old_shop_system(self):\n"
         "        self.line(\"OS-004711\", 250, pieces=None)\n"
         "        self.handed(\"GB-1\", \"OS-004711\", 2)\n"
         "        run.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.cents(), [500])\n\n"
         "    def test_open_refunds_are_sent_once"),
    ]),
    (LS, "2026-03-10T10:30", "Noor Haddou", SCANNER, [
        (_SCAN, '    log.info("scan taken id=%s msg=%s press=%s scanner=%s order=%s sku=%s qty=%d", ident, message["msg"], '
         'message["press"],\n             message["scanner"], message["order"], message["sku"], message["qty"])\n',
         '    log.info("scan taken id=%s msg=%s press=%s scanner=%s kind=%s order=%s sku=%s qty=%d", ident, message["msg"],\n'
         '             message["press"], message["scanner"], message.get("kind", "old"), message["order"], message["sku"],\n'
         '             message["qty"])\n'),
    ]),
    (CO, "2026-03-12T13:45", "Mirela Dobre", APP, [
        (_INTAKE, '    log.info("hand-back taken id=%s msg=%s press=%s handheld=%s order=%s sku=%s qty=%d reason=%s", ident, '
         'message["msg"],\n             message["press"], message["handheld"], message["order"], message["sku"], message["qty"], '
         'message["reason"])\n',
         '    log.info("hand-back taken id=%s msg=%s press=%s handheld=%s app=%s order=%s sku=%s qty=%d reason=%s", ident,\n'
         '             message["msg"], message["press"], message["handheld"], message.get("app", "3"), message["order"],\n'
         '             message["sku"], message["qty"], message["reason"])\n'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "refunded", "complain", "mistake")
GIVEAWAY = (r"WHERE msg = \?", r"two alike are two", r"line\[.cents.\] \* item\[.qty.\]", r"has no pieces",
            r"if item\[.reason.\] == .damaged.:", r"midnight rounds are still", r"percent = FOOD", r"no look in the catalogue",
            r"again the same night", r"is back the same evening")
SOURCES = {
    "cause": [("HB-2570", r"(?m)^\s*20\. "), ("logs:takeback-door", r"press=\d+ handheld="),
              ("records:checkout-api/takeback_door", r"'DM-"), ("HB-2572", r"sends it again"),
              ("checkout-api/docs/takeback_door.md", r"the count of the press"),
              ("HB-2573", r"one can"), ("records:settlement-worker/takeback_refunds", r"INSERT INTO \"?lines"),
              ("HB-2574", r"an earlier delivery"), ("settlement-worker/docs/takeback_claims.md", r"broken when it arrives"),
              ("HB-2575", r"no signal"), ("ledger-service/docs/takeback_stock.md", r"delivery that did not happen"),
              ("logs:takeback-stock", r"move made"), ("HB-2576", r"21 %"), ("deploys:takeback-door", r"keep_without_signal")],
    "repair": [("HB-2577", r"as they stand"), ("checkout-api/docs/takeback_door.md", r"## Putting a hand-back right"),
               ("checkout-api/docs/takeback_door.md", r"state `double`"),
               ("settlement-worker/docs/takeback_refunds.md", r"## Putting a refund right"),
               ("settlement-worker/docs/takeback_refunds.md", r"we do not ask for it back"),
               ("settlement-worker/docs/takeback_claims.md", r"## Putting a claim right"),
               ("ledger-service/docs/takeback_stock.md", r"put right with more moves"),
               ("ledger-service/docs/takeback_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/takeback_books.md", r"what its customer should have had"),
               ("checkout-api/docs/takeback_door.md", r"no log lines")],
    "sibling": [("HB-2578", r"send it again"), ("ledger-service/docs/takeback_hall.md", r"by its number, is taken once"),
                ("checkout-api/docs/takeback_signal.md", r"Every sending counts")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2570", r"\bapp\b"),
               ("HB-2570", r"scanners")],
}
REPAIRS = {"takeback_door": ("handbacks",), "takeback_refunds": ("handbacks", "refunds", "write_offs"),
           "takeback_claims": ("handbacks", "claims", "credits"), "takeback_stock": ("moves",),
           "takeback_books": ("incoming", "entries")}
NIGHTLY = [(SW, "02:30", "python3 -m settlement_worker.takeback_refunds --store {takeback_refunds} run --day {tomorrow}"),
           (SW, "02:45", "python3 -m settlement_worker.takeback_claims --store {takeback_claims} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.takeback_books --store {takeback_books} book --day {tomorrow}"),
           (LS, "23:30", "python3 -m ledger_service.takeback_stock --store {takeback_stock} sort --day {today}")]
OTHER_HOURS = ("06:00", "06:30", "07:00")  # the transfer, the claims and the statements

# The days, counted from the hand-out, a Friday.
FIRST, PACKS_DAY, AGAIN_DAY, QUEUE_DAY, LATER_DAY, HOUSE_DAY, APP_DAY, SCANNER_DAY = -19, -10, -9, -8, -7, -6, -4, -3
HOUR, MINUTE = 3600 * 1000, 60 * 1000
SHOPS = ("assen", "breda", "delft", "gouda", "venlo")
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden")
NAMES = {"veldhof": "Veldhof", "brandts": "Brandts", "noordkade": "Noordkade", "terlinden": "Terlinden"}
TRIAL = "S-6"  # the scanner that tries sending again
# (sku, name, cents of one of the line, pieces in one, vat, supplier, what one piece costs us, sold from day)
GOODS = [(sku, name, cents, pieces, vat, supplier, cost, since) for sku, name, cents, pieces, vat, supplier, cost, since in (
    ("A-101", "jar of pesto", 240, 1, 9, "Molenhoek", 132, -99), ("A-102", "bag of rice", 189, 1, 9, "Van Aken", 98, -99),
    ("A-103", "pack of coffee", 649, 1, 9, "Van Aken", 402, -99), ("A-104", "bottle of olive oil", 795, 1, 9, "Van Aken", 510, -99),
    ("A-105", "carton of oat drink", 219, 1, 9, "Zuivel Bree", 118, -99), ("A-106", "loaf of spelt bread", 325, 1, 9, "Bakhuis", 140, -99),
    ("A-107", "tub of hummus", 199, 1, 9, "Molenhoek", 96, -99), ("A-108", "piece of old cheese", 560, 1, 9, "Zuivel Bree", 338, -99),
    ("A-109", "bag of walnuts", 435, 1, 9, "Van Aken", 250, -99), ("A-110", "jar of apple sauce", 165, 1, 9, "Molenhoek", 82, -99),
    ("A-111", "tray of eggs", 389, 1, 9, "Zuivel Bree", 216, -99), ("A-112", "bottle of apple juice", 279, 1, 9, "Molenhoek", 150, -99),
    ("A-113", "box of muesli", 369, 1, 9, "Bakhuis", 190, -99), ("A-114", "pot of yoghurt", 145, 1, 9, "Zuivel Bree", 71, -99),
    ("M-201", "six-pack of tomato cans", 539, 6, 9, "Molenhoek", 48, PACKS_DAY),
    ("M-202", "four-pack of yoghurt", 479, 4, 9, "Zuivel Bree", 68, PACKS_DAY),
    ("M-203", "six-pack of sparkling water", 415, 6, 9, "Van Aken", 37, PACKS_DAY),
    ("M-204", "twelve-pack of rusks", 1055, 12, 9, "Bakhuis", 51, PACKS_DAY),
    ("H-301", "bottle of washing liquid", 899, 1, 21, "Schoonen", 480, HOUSE_DAY),
    ("H-302", "roll of bin bags", 275, 1, 21, "Schoonen", 120, HOUSE_DAY),
    ("H-303", "bottle of dish soap", 229, 1, 21, "Schoonen", 105, HOUSE_DAY),
    ("H-304", "pack of sponges", 185, 1, 21, "Schoonen", 76, HOUSE_DAY),
)]
GOOD = {g[0]: g for g in GOODS}
REASONS = ("unwanted",) * 7 + ("damaged",) * 7 + ("wrong",) * 3 + ("faulty",) * 3


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def share(cents, qty, pieces):
    return -(-cents * qty // (pieces or 1))


def vat_of(cents, percent):
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def on_sale(r, day, food_only=False):
    """A thing of the catalogue as it is sold that day. The new ones are bought a lot."""
    new = [g for g in GOODS if -99 < g[7] <= day and not (food_only and g[4] != 9)]
    if new and r.chance(0.3):
        return r.pick(new)
    return r.pick([g for g in GOODS if g[7] == -99])


def happenings(s):
    """What customers gave the drivers, a press at a time, and what the handhelds made of it."""
    found, taken = [], set()

    def order_no(r):
        while True:
            number = "OR%07d" % r.between(2000000, 8999999)
            if number not in taken:
                taken.add(number)
                return number

    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("handed", day)
        for _ in range(r.between(105, 125) * (60 if weekday(day) == 5 else 100) // 100):
            delivered, later, night = day, False, False
            if day >= LATER_DAY and r.chance(0.28):
                delivered, later = day - r.between(1, 6), True
                delivered -= weekday(delivered) == 6
            elif r.chance(0.06) and weekday(day - 1) != 6 and day > FIRST:
                delivered, night = day - 1, True
            good = on_sale(r, delivered)
            order, shop = order_no(r), r.pick(SHOPS)
            visit = order_no(r) if later else order
            qty = r.pick((1, 1, 1, 1, 2)) if good[3] == 1 else r.pick((1, 1, 1, 2, good[3]))
            one = {"order": order, "visit": visit, "shop": shop, "sku": good[0], "good": good, "qty": qty,
                   "pieces": good[3], "bought": qty if good[3] == 1 else r.pick((1, 1, 2)),
                   "reason": r.pick(REASONS), "carrier": r.pick(CARRIERS), "handheld": "H-%02d" % r.between(1, 24),
                   "day": day, "delivered": delivered, "later": later, "night": night}
            if later and r.chance(0.2):  # what is bad often shows at home
                one["reason"] = "faulty"
            one["pressed"] = s.at(day, "00:10") + r.between(0, 35 * MINUTE) if night else s.at(day, "10:00") + r.between(0, 9 * HOUR)
            found.append(one)
            if r.chance(0.07):  # another one of the same, pressed again
                second = dict(one, pressed=one["pressed"] + r.between(20, 150) * 1000, second_of=one)
                one["followed"] = True
                if one["pieces"] == 1:
                    one["bought"] = second["bought"] = max(2, one["bought"])
                found.append(second)
    found.sort(key=lambda one: one["pressed"])
    r, counts = s.stream("presses"), {}
    for one in found:
        counts.setdefault(one["handheld"], r.between(3000, 9000))
        counts[one["handheld"]] += 1
        one["press"] = counts[one["handheld"]]
    receipts, r = [], s.stream("receipts")
    for one in found:
        at = one["pressed"] + r.between(2, 20) * 1000
        late = one["day"] >= QUEUE_DAY and one["day"] <= -2 and not one["night"] and r.chance(0.16 if one["reason"] == "faulty" else 0.09)
        if one.get("second_of"):  # pressed at the same door, it goes out with the first
            first = one["second_of"]
            late = first["late"]
            if late:
                at = first["receipts"][0]["at"] + one["pressed"] - first["pressed"]
        elif late:
            at = s.at(min(-1, one["day"] + r.between(1, 3)), "07:00") + r.between(0, 13 * HOUR)
        one["late"] = late
        one["receipts"] = [{"one": one, "at": at, "again": False}]
        if one["pressed"] >= s.at(AGAIN_DAY, "06:30") and r.chance(0.2 if one["reason"] == "damaged" else 0.09):
            one["receipts"].append({"one": one, "at": at + r.between(20, 150) * 1000, "again": True})
        receipts += one["receipts"]
    receipts.sort(key=lambda x: (x["at"], x["one"]["press"], x["one"]["handheld"]))
    msg, ident = s.stream("msg").between(310000, 330000), s.stream("handback ids").between(40000, 45000)
    for receipt in receipts:
        msg += r.between(1, 3)
        ident += 1
        receipt["msg"], receipt["id"] = "DM-%d" % msg, "GB-%d" % ident
    return found, receipts


def judge(one, receipt):
    """What is right for a receipt, and what the released code made of it."""
    good = one["good"]
    double = receipt["again"]
    due = 0 if double else share(good[2], one["qty"], one["pieces"])
    made = good[2] * one["qty"]
    right_claim = None
    if not double and one["reason"] == "damaged" and not one["later"]:
        right_claim = ("carrier", one["carrier"])
    elif not double and one["reason"] == "faulty":
        right_claim = ("supplier", good[5])
    claim = ("carrier", one["carrier"]) if one["reason"] == "damaged" else (
        ("supplier", good[5]) if one["reason"] == "faulty" else None)
    receipt.update(double=double, due=due, made=made, right_claim=right_claim, claim=claim,
                   claim_cents=good[6] * one["qty"])


def tag(s, receipts):
    """What a receipt is evidence of. Everything made from it carries that, in every store and log."""
    for x in receipts:
        one, tags = x["one"], []
        if x["double"]:
            tags = ["double"]
        else:
            tags = (["piece"] if x["made"] != x["due"] else []) + (
                ["later"] if one["later"] and one["reason"] == "damaged" else []) + (["vat"] if one["good"][4] != 9 else [])
            if one["reason"] in ("damaged", "faulty") and not any(
                    y["at"] < s.at(one["day"], "23:30") for y in one["receipts"]):
                tags.append("shelf")
        x["tags"] = tags


def marks(s, tags, ms):
    """The tags of something made at that time: its fault, and what suspicion it is too early for."""
    if not tags:
        return []
    return list(tags) + (["before-app"] if ms < s.at(APP_DAY) else []) + (
        ["before-scanner"] if "shelf" in tags and ms < s.at(SCANNER_DAY) else [])


def intake(s, receipts):
    store, signal = s.store(CO, "takeback_door"), s.store(CO, "takeback_signal")
    per = {}
    for receipt in receipts:
        one = receipt["one"]
        store.execute("INSERT INTO handbacks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'taken')", (
            receipt["id"], receipt["msg"], one["order"], one["visit"], one["sku"], one["qty"], one["reason"],
            one["carrier"], s.day(one["day"]), s.stamp(receipt["at"])))
        tags = marks(s, receipt["tags"], receipt["at"])
        s.mark(receipt["id"], *tags)
        app = " app=4" if receipt["at"] >= s.at(APP_DAY, "10:15") else ""
        s.log("takeback-door", "td-1", receipt["at"], "INFO", "intake",
              "hand-back taken id=%s msg=%s press=%d handheld=%s%s order=%s sku=%s qty=%d reason=%s" % (
                  receipt["id"], receipt["msg"], one["press"], one["handheld"], app, one["order"], one["sku"], one["qty"],
                  one["reason"]), *tags)
        signal.execute("INSERT INTO seen VALUES (?)", (receipt["msg"],))
        key = (one["handheld"], s.day(one["day"]))
        per[key] = per.get(key, 0) + 1
        s.log("takeback-signal", "ts-1", receipt["at"] + 40, "INFO", "count",
              "sending counted msg=%s handheld=%s" % (receipt["msg"], one["handheld"]),
              *(marks(s, ["double"], receipt["at"]) if receipt["double"] else []))
    signal.executemany("INSERT INTO counts VALUES (?, ?, ?)", [key + (n,) for key, n in sorted(per.items())])
    store.commit()
    signal.commit()


def feed(s, found, receipts):
    """The lines the settlement worker takes over, of these orders and of all the others."""
    store = s.store(SW, "takeback_refunds")
    r = s.stream("feed")
    wrong = {(x["one"]["order"], x["one"]["sku"]) for x in receipts if "piece" in x["tags"]}
    lines = {}
    for one in found:
        lines[(one["order"], one["sku"])] = one
    for (order, sku), one in sorted(lines.items(), key=lambda item: (item[1]["delivered"], item[0])):
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", (order, sku, one["good"][2], one["pieces"],
                                                                  s.day(one["delivered"])))
        ms = s.at(one["delivered"], "08:00") + r.between(0, 2 * HOUR)
        s.log("takeback-refunds", "tr-1", ms, "INFO", "feed", "line taken over order=%s sku=%s cents=%d pieces=%d" % (
            order, sku, one["good"][2], one["pieces"]), *(marks(s, ["piece"], ms) if (order, sku) in wrong else []))
    for day in range(-13, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("other lines", day)
        for _ in range(r.between(850, 950)):
            good = on_sale(r, day)
            s.log("takeback-refunds", "tr-1", s.at(day, "08:00") + r.between(0, 11 * HOUR), "INFO", "feed",
                  "line taken over order=OR%07d sku=%s cents=%d pieces=%d" % (r.between(9000000, 9999999), good[0], good[2],
                                                                             good[3]))
    store.executemany("INSERT INTO handbacks VALUES (?, ?, ?, ?, ?, ?, ?, 'taken')", [
        (x["id"], x["one"]["order"], x["one"]["sku"], x["one"]["qty"], x["one"]["reason"], s.day(x["one"]["day"]),
         s.stamp(x["at"])) for x in receipts])


def old_orders(s):
    """A few things of orders of the old shop system: no pieces on their lines."""
    r, found = s.stream("old orders"), []
    for number in sorted({r.between(3000, 9800) for _ in range(14)}):
        good = r.pick([g for g in GOODS if g[7] == -99])
        day = -r.between(2, 12)
        day -= weekday(day) == 6
        found.append({"order": "OS-%06d" % number, "sku": good[0], "good": good, "qty": 1, "pieces": 1, "old": True,
                      "day": day, "delivered": day, "visit": "OS-%06d" % number, "shop": r.pick(SHOPS),
                      "reason": r.pick(("unwanted", "wrong")), "carrier": r.pick(CARRIERS), "later": False,
                      "handheld": "H-%02d" % r.between(1, 24), "late": False, "night": False, "bought": 1,
                      "pressed": s.at(day, "12:00") + r.between(0, 6 * HOUR)})
    return found


def refunds(s, receipts):
    """What the released run and the transfers made of the hand-backs."""
    store, r = s.store(SW, "takeback_refunds"), s.stream("refunds")
    number, rows = r.between(61000, 68000), []
    for day in range(FIRST, 1):
        start = ms = s.at(day, "02:30") + r.between(400, 2000)
        due = sorted((x for x in receipts if "refund" not in x and x["at"] < s.at(day)), key=lambda x: (s.stamp(x["at"]), x["id"]))
        for x in due:
            one = x["one"]
            number, ms = number + 1, ms + r.between(3, 30)
            sent = next((d for d in range(day, 0) if weekday(d) in (0, 3)), None)
            row = x["refund"] = {"id": "GR-%d" % number, "cents": x["made"], "day": day, "sent": sent, "of": x}
            rows.append(row)
            row["pieces_off"] = not x["double"] and x["made"] != x["due"]
            tags = marks(s, x["tags"], ms)
            s.mark(row["id"], *tags)
            s.log("takeback-refunds", "tr-1", ms, "INFO", "run", "refund made refund=%s handback=%s order=%s sku=%s cents=%d" % (
                row["id"], x["id"], one["order"], one["sku"], row["cents"]), *tags)
        s.log("takeback-refunds", "tr-1", max(ms, start) + 60, "INFO", "run", "run finished made=%d" % len(due))
        if weekday(day) in (0, 3) and day < 0:
            out = [row for row in rows if row["sent"] == day]
            s.log("takeback-refunds", "tr-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent refunds=%d cents=%d" % (len(out), sum(row["cents"] for row in out)))
    for row in rows:
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["of"]["id"], row["of"]["one"]["order"], row["of"]["one"]["sku"], row["cents"],
            "sent" if row["sent"] is not None else "open", s.day(row["day"]),
            s.day(row["sent"]) if row["sent"] is not None else None))
    return rows


def claims(s, receipts):
    store, r = s.store(SW, "takeback_claims"), s.stream("claims")
    store.executemany("INSERT INTO costs VALUES (?, ?, ?)", [(g[0], g[5], g[6]) for g in GOODS])
    store.executemany("INSERT INTO handbacks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'taken')", [
        (x["id"], x["one"]["order"], x["one"]["visit"], x["one"]["sku"], x["one"]["qty"], x["one"]["reason"],
         x["one"]["carrier"], s.day(x["one"]["delivered"]), s.day(x["one"]["day"]), s.stamp(x["at"])) for x in receipts])
    number, rows = r.between(11000, 15000), []
    for day in range(FIRST, 1):
        ms = s.at(day, "02:45") + r.between(400, 2000)
        due = sorted((x for x in receipts if x["claim"] and "claimed" not in x and x["at"] < s.at(day)),
                     key=lambda x: (s.stamp(x["at"]), x["id"]))
        for x in due:
            number, ms = number + 1, ms + r.between(3, 30)
            sent = next((d for d in range(day, 0) if weekday(d) == 0), None)
            row = x["claimed"] = {"id": "CL-%d" % number, "party": x["claim"][0], "name": x["claim"][1],
                                  "cents": x["claim_cents"], "day": day, "sent": sent, "of": x}
            rows.append(row)
            row["later_off"] = not x["double"] and x["one"]["later"] and x["claim"][0] == "carrier"
            tags = marks(s, x["tags"], ms)
            s.mark(row["id"], *tags)
            s.log("takeback-claims", "tc-1", ms, "INFO", "run", "claim made claim=%s handback=%s party=%s name=%s cents=%d" % (
                row["id"], x["id"], row["party"], row["name"], row["cents"]), *tags)
        s.log("takeback-claims", "tc-1", ms + 60, "INFO", "run", "run finished made=%d" % len(due))
        if weekday(day) == 0 and day < 0:
            ms = s.at(day, "06:30") + r.between(300, 2000)
            for row in [row for row in rows if row["sent"] == day]:
                ms += r.between(3, 30)
                s.log("takeback-claims", "tc-1", ms, "INFO", "send", "claim sent claim=%s name=%s cents=%d" % (
                    row["id"], row["name"], row["cents"]), *marks(s, row["of"]["tags"], ms))
    for row in rows:
        store.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["of"]["id"], row["party"], row["name"], row["cents"], "sent" if row["sent"] is not None else "open",
            s.day(row["day"]), s.day(row["sent"]) if row["sent"] is not None else None))
    return rows


def by_hand(s, made, charged):
    """What somebody at the desk had settled before anybody looked for a cause."""
    money, claim_store = s.store(SW, "takeback_refunds"), s.store(SW, "takeback_claims")
    over = [row for row in made if row["pieces_off"] and row["sent"] is not None and row["sent"] < -2][2::5][:4]
    for n, row in enumerate(over):
        row["settled"] = True
        money.execute("INSERT INTO write_offs VALUES (?, ?, ?, 'Sanne de Wit')", (
            row["id"], row["cents"] - row["of"]["due"], s.day(-2 + n % 2)))
    credited = [row for row in charged if row["later_off"] and row["sent"] is not None and row["sent"] < -2][1::3][:3]
    for n, row in enumerate(credited):
        row["settled"] = True
        claim_store.execute("INSERT INTO credits VALUES (?, ?, ?, 'Sanne de Wit')", (row["id"], row["cents"], s.day(-2 + n % 2)))
    money.commit()
    claim_store.commit()
    return over, credited


def hall(s, found):
    """What the hall scanned, and what the released sort made of it."""
    scans_store, stock = s.store(LS, "takeback_hall"), s.store(LS, "takeback_stock")
    r, planned = s.stream("hall"), []
    for one in found:
        ms = s.at(one["day"], "01:00") + r.between(0, 20 * MINUTE) if one["night"] else (
            s.at(one["day"], "19:00") + r.between(0, int(3.5 * HOUR)))
        planned.append({"at": ms, "day": one["day"], "order": one["order"], "sku": one["sku"], "qty": one["qty"], "one": one})
    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("not delivered", day)
        for _ in range(r.between(12, 22)):
            good = on_sale(r, day)
            planned.append({"at": s.at(day, "19:00") + r.between(0, int(3.5 * HOUR)), "day": day,
                            "order": "OR%07d" % r.between(1000000, 1999999), "sku": good[0], "qty": 1, "one": None})
    planned.sort(key=lambda x: (x["at"], x["order"], x["sku"]))
    r = s.stream("scans")
    counts, again, copies = {}, s.stream("scans sent again"), []
    for scan in planned:
        scanner = "S-%d" % r.between(1, 6)
        counts.setdefault(scanner, r.between(20000, 40000))
        counts[scanner] += 1
        scan.update(scanner=scanner, press=counts[scanner])
        if scanner == TRIAL and scan["at"] >= s.at(SCANNER_DAY, "10:15") and again.chance(0.3):
            copies.append(dict(scan, at=scan["at"] + again.between(20, 150) * 1000, copy_of=scan))
            if scan["one"]:
                scan["one"]["scanned_twice"] = True
    done = sorted(planned + copies, key=lambda x: (x["at"], x["order"], x["sku"]))  # numbered as they come in
    ident, msg = r.between(52000, 57000), r.between(810000, 830000)
    for scan in done:
        ident, msg = ident + 1, msg + r.between(1, 3)
        scanner = scan["scanner"]
        scan.update(id="HS-%d" % ident, msg="HM-%d" % msg)
        row = (scan["order"], scan["sku"], scan["qty"], s.day(scan["day"]), s.stamp(scan["at"]))
        scans_store.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (scan["id"], scan["msg"], scanner) + row)
        stock.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)", (scan["id"],) + row)
        kind = " kind=new" if scan["at"] >= s.at(SCANNER_DAY, "10:15") else ""
        shelf = [t for x in scan["one"]["receipts"] for t in x["tags"] if t == "shelf"] if scan["one"] else []
        tags = marks(s, shelf[:1], scan["at"])
        s.mark(scan["id"], *tags)
        s.log("takeback-hall", "th-1", scan["at"], "INFO", "scan",
              "scan taken id=%s msg=%s press=%d scanner=%s%s order=%s sku=%s qty=%d" % (
                  scan["id"], scan["msg"], scan["press"], scanner, kind, scan["order"], scan["sku"], scan["qty"]), *tags)
    return done


def sort(s, scans, receipts):
    store, r = s.store(LS, "takeback_stock"), s.stream("sort")
    store.executemany("INSERT INTO reasons VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["one"]["order"], x["one"]["sku"], x["one"]["qty"], x["one"]["reason"], s.day(x["one"]["day"]),
         s.stamp(x["at"])) for x in receipts])
    for x in receipts:
        s.log("takeback-stock", "tk-1", x["at"] + 900, "INFO", "feed", "hand-back taken over handback=%s order=%s reason=%s" % (
            x["id"], x["one"]["order"], x["one"]["reason"]), *(["late-word"] if x["one"]["late"] else []),
            *marks(s, [t for t in x["tags"] if t in ("shelf", "double")], x["at"]))
    number = r.between(71000, 76000)
    moves = []
    for day in range(FIRST, 0):
        ms = s.at(day, "23:30") + r.between(400, 2000)
        night = [x for x in scans if x["day"] == day]
        for scan in night:
            one = scan["one"]
            number, ms = number + 1, ms + r.between(2, 20)
            known = one and any(x["at"] < s.at(day, "23:30") for x in one["receipts"])
            bad = bool(one) and one["reason"] in ("damaged", "faulty")
            kind = "writeoff" if known and bad else "restock"
            move = {"id": "MV-%d" % number, "scan": scan, "kind": kind, "day": day, "off": bad and kind == "restock"}
            moves.append(move)
            tags = marks(s, ["shelf"] if move["off"] else [], ms)
            s.mark(move["id"], *tags)
            store.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?)", (
                move["id"], scan["id"], scan["sku"], kind, scan["qty"], s.day(day)))
            s.log("takeback-stock", "tk-1", ms, "INFO", "sort", "move made move=%s scan=%s sku=%s kind=%s qty=%d" % (
                move["id"], scan["id"], scan["sku"], kind, scan["qty"]), *tags)
        s.log("takeback-stock", "tk-1", ms + 60, "INFO", "sort", "sort finished made=%d" % len(night))
    store.commit()
    return moves


def books(s, found, made):
    store, r = s.store(LS, "takeback_books"), s.stream("books")
    store.executemany("INSERT INTO products VALUES (?, ?, ?)", [(g[0], g[1], g[4]) for g in GOODS])
    store.executemany("INSERT OR IGNORE INTO orders VALUES (?, ?)", sorted({(one["order"], one["shop"]) for one in found}))
    store.executemany("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", [
        (row["id"], row["of"]["one"]["order"], row["of"]["one"]["sku"], row["cents"], s.day(row["day"])) for row in made])
    number, entries = r.between(21000, 26000), []
    for day in range(FIRST, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for row in sorted((x for x in made if x["day"] == day), key=lambda x: x["id"]):
            x, one = row["of"], row["of"]["one"]
            number, ms = number + 1, ms + r.between(3, 30)
            vat = vat_of(row["cents"], 9)
            entry = {"id": "BE-%d" % number, "shop": one["shop"], "cents": -row["cents"], "vat": -vat, "day": day, "of": row}
            entries.append(entry)
            entry["vat_off"] = not x["double"] and one["good"][4] != 9
            tags = marks(s, x["tags"], ms)
            s.mark(entry["id"], *tags)
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                entry["id"], one["shop"], row["id"], one["order"], entry["cents"], entry["vat"], s.day(day)))
            s.log("takeback-books", "tb-1", ms, "INFO", "book", "entry booked entry=%s ref=%s shop=%s cents=%d" % (
                entry["id"], row["id"], one["shop"], entry["cents"]), *tags)
    for monday in (-18, -11, -4):
        for shop in SHOPS:
            week = [e for e in entries if e["shop"] == shop and monday - 7 <= e["day"] < monday]
            if not week:
                continue
            ident = "BS-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            cents, vat = sum(e["cents"] for e in week), sum(e["vat"] for e in week)
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?, ?)", (
                ident, shop, s.day(monday - 7), cents, vat, s.day(monday)))
            s.log("takeback-books", "tb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d vat=%d" % (ident, cents, vat))
    store.commit()
    return entries


def background(s):
    hosts = (("td-1", "takeback-door"), ("ts-1", "takeback-signal"), ("tr-1", "takeback-refunds"), ("tc-1", "takeback-claims"),
             ("th-1", "takeback-hall"), ("tk-1", "takeback-stock"), ("tb-1", "takeback-books"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 14)):
            s.log("takeback-door", "td-1", s.at(day, "08:00") + r.between(0, 12 * HOUR), "WARN", "intake",
                  "gateway slow seconds=%d" % r.between(5, 40))
        for _ in range(r.between(3, 9)):
            s.log("takeback-books", "tb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(s, found, moves, entries):
    """The numbered list of HB-2570: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    scan_of = {}
    for move in moves:
        if move["scan"]["one"]:
            scan_of[id(move["scan"]["one"])] = move

    def flags(one):
        had = set()
        for x in one["receipts"]:
            if x["double"]:
                had.add("twice")
                continue
            if x["refund"]["pieces_off"]:
                had.add("pieces")
            if x.get("claimed", {}).get("later_off"):
                had.add("later")
        if one.get("scanned_twice"):
            had.add("hall")
        if one.get("old"):
            return had
        if id(one) in scan_of and scan_of[id(one)]["off"]:
            had.add("shelf")
        if one["good"][4] != 9:
            had.add("vat")
        return had

    def pick(fault, test):
        for one in found:
            if (one["order"] not in used and flags(one) == ({fault} if fault else set()) and not one.get("second_of")
                    and test(one)):
                used.add(one["order"])
                return one
        raise LookupError("no hand-back for report %d" % (len(lines) + 1))

    name = lambda one: one["good"][1]
    day = lambda one: s.day(one["day"])
    refund = lambda one: one["receipts"][0]["refund"]
    claim = lambda one: one["receipts"][0].get("claimed")
    plain = lambda one: not one.get("followed") and not one["late"] and not one["night"]
    sent = lambda one: all(x["refund"]["sent"] is not None for x in one["receipts"])
    stated = lambda one: all(x["refund"]["day"] < -4 for x in one["receipts"])  # on a statement of a shop
    lines = []

    one = pick("twice", lambda o: plain(o) and not o["later"] and o["qty"] == 1 and o["bought"] == 1 and sent(o))
    lines.append(("Order %s, gave the driver one %s on %s and sees %s come in on her account two times." % (
        one["order"], name(one), day(one), euro(refund(one)["cents"])), "twice"))
    one = pick("pieces", lambda o: plain(o) and o["sku"] == "M-201" and o["qty"] == 1 and sent(o)
               and not refund(o).get("settled"))
    lines.append(("Order %s, handed the driver one can of a six-pack of tomatoes and got %s, the price of all six." % (
        one["order"], euro(refund(one)["cents"])), "pieces"))
    one = pick("later", lambda o: plain(o) and claim(o)["sent"] is not None and not claim(o).get("settled"))
    lines.append(("%s: you charge us %s for a broken %s of order %s. We brought that order on %s and nobody said a word." % (
        NAMES[one["carrier"]], euro(claim(one)["cents"]), name(one), one["order"], s.day(one["delivered"])), "later"))
    one = pick(None, lambda o: o.get("followed") and o["pieces"] == 1 and len(o["receipts"]) == 1 and sent(o) and o["qty"] == 1
               and not o["late"] and o["good"][4] == 9 and not o["later"]
               and any(p.get("second_of") is o and len(p["receipts"]) == 1 and not flags(p) for p in found))
    lines.append(("Order %s, %s for a %s on %s, two times over. That is double, surely?" % (
        one["order"], euro(refund(one)["cents"]), name(one), day(one)), None))
    one = pick("shelf", lambda o: plain_late(o) and o["reason"] == "damaged" and o["day"] < APP_DAY)
    lines.append(("Hall: a %s of order %s came in broken on %s, and the screen counts it as one we can sell." % (
        name(one), one["order"], day(one)), "shelf"))
    one = pick("vat", lambda o: plain(o) and not o["later"] and refund(o)["day"] < -2 and sent(o))
    lines.append(("Shop in %s: the refund for the %s of order %s takes less VAT off our account than the sale put on it." % (
        one["shop"].capitalize(), name(one), one["order"]), "vat"))
    one = pick(None, lambda o: o["day"] == -1 and plain(o) and o["pieces"] == 1 and refund(o)["sent"] is None)
    lines.append(("Order %s, gave a %s to the driver yesterday and there is no money yet." % (one["order"], name(one)), None))
    one = pick("twice", lambda o: plain(o) and not o["later"] and o["qty"] == 1 and o["bought"] == 1 and stated(o))
    lines.append(("Shop in %s: our statement has the %s of order %s coming back twice. The customer bought one." % (
        one["shop"].capitalize(), name(one), one["order"]), "twice"))
    one = pick(None, lambda o: plain(o) and not o["later"] and o["reason"] == "damaged" and claim(o)["sent"] is not None)
    lines.append(("%s: we are charged for a %s of order %s. Our driver says he did not drop anything." % (
        NAMES[one["carrier"]], name(one), one["order"]), None))
    one = pick("pieces", lambda o: plain(o) and o["sku"] == "M-202" and o["qty"] == 1 and not refund(o).get("settled"))
    lines.append(("Shop in %s: order %s, one pot of a four-pack of yoghurt, and %s goes off our account." % (
        one["shop"].capitalize(), one["order"], euro(refund(one)["cents"])), "pieces"))
    one = pick(None, lambda o: plain(o) and o["good"][4] == 9 and o["sku"] == "A-103" and o["qty"] == 1 and not o["later"])
    lines.append(("Shop in %s: on the refund for the coffee of order %s the VAT is less than a tenth. Should that not be more "
                  "than a sixth?" % (one["shop"].capitalize(), one["order"]), None))
    one = pick("shelf", lambda o: plain_late(o) and o["reason"] == "faulty")
    lines.append(("Hall: the %s of order %s was handed over as bad on %s. It is on the list of what can be picked." % (
        name(one), one["order"], day(one)), "shelf"))
    one = pick(None, lambda o: plain(o) and o["reason"] == "unwanted" and o["good"][4] == 9 and not o["later"]
               and scan_of[id(o)]["kind"] == "restock")
    lines.append(("Hall: order %s gave a %s to the driver on %s and it stands with the goods for sale again. May that be?" % (
        one["order"], name(one), day(one)), None))
    one = pick("later", lambda o: plain(o) and claim(o)["sent"] is not None and not claim(o).get("settled"))
    lines.append(("%s: a claim on us about order %s, which we delivered on %s. Our man has no note of anything broken." % (
        NAMES[one["carrier"]], one["order"], s.day(one["delivered"])), "later"))
    one = pick("twice", lambda o: plain(o) and not o["later"] and o["reason"] == "damaged" and o["qty"] == 1
               and o["bought"] == 1 and claim(o)["sent"] is not None)
    lines.append(("%s: order %s, you charge us for two broken %ss and the customer had bought one." % (
        NAMES[one["carrier"]], one["order"], name(one).split(" of ")[0]), "twice"))
    one = pick(None, lambda o: o["later"] and o["reason"] == "faulty" and plain(o) and claim(o)["sent"] is not None)
    lines.append(("Supplier %s: you claim a bad %s of order %s from us. It was handed over %s days after it was delivered." % (
        one["good"][5], name(one), one["order"], one["day"] - one["delivered"]), None))
    one = pick("pieces", lambda o: plain(o) and o["pieces"] > 1 and o["qty"] == o["pieces"] and sent(o)
               and not refund(o).get("settled"))
    lines.append(("Order %s, gave the whole %s to the driver and got %s, many times what she paid." % (
        one["order"], name(one), euro(refund(one)["cents"])), "pieces"))
    twice = {m["scan"]["order"] for m in moves if m["scan"].get("copy_of")}
    empty = next(m for m in moves if m["scan"]["one"] is None and m["day"] >= -6 and m["scan"]["order"] not in used | twice)
    used.add(empty["scan"]["order"])
    lines.append(("Hall: order %s is booked in as goods for sale and no driver wrote anything about it." % empty["scan"]["order"],
                  None))
    one = pick("vat", lambda o: plain(o) and o["day"] >= -3)
    lines.append(("Shop in %s: order %s, a %s handed over, and the VAT on the refund does not fit what such a thing has." % (
        one["shop"].capitalize(), one["order"], name(one)), "vat"))
    one = pick(None, lambda o: plain(o) and weekday(o["day"]) == 3 and sent(o) and o["pieces"] == 1 and o["day"] < -4)
    lines.append(("Order %s, gave a %s to the driver on %s and the money only left us on %s. Why so long?" % (
        one["order"], name(one), day(one), s.day(refund(one)["sent"])), None))
    check_reports(lines, found, moves)
    return lines


def check_reports(lines, found, moves):
    """What the records have behind the order of each report is what the key says, and nothing where it says none."""
    for number, (text, fault) in enumerate(lines, 1):
        order = re.search(r"O[RS]-?\d+", text).group()
        had = set()
        for one in found:
            if order in (one["order"], one["visit"]):
                for x in one["receipts"]:
                    had |= {"twice"} if x["double"] else set()
                    had |= {"pieces"} if not x["double"] and x["refund"]["pieces_off"] else set()
                    had |= {"later"} if x.get("claimed", {}).get("later_off") else set()
                    had |= {"vat"} if not x["double"] and one["good"][4] != 9 else set()
        for move in moves:
            if move["scan"]["order"] == order:
                had |= {"shelf"} if move["off"] else set()
                had |= {"hall"} if move["scan"].get("copy_of") else set()
        if had != ({fault} if fault else set()):
            raise ValueError("report %d, order %s: the records have %s behind it, the key %s" % (number, order, had, fault))


def plain_late(one):
    return one["late"] and not one.get("followed") and len(one["receipts"]) == 1


def tracker(s, lines, over, credited):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2570, "bug", "open", s.at(-3, "09:10"), "Complaints about goods given to the driver",
             "Customers, shops, carriers and the hall. All about things a driver was given at a door. I keep one list and add to "
             "it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:20"),
               "This is the new app. It went on the handhelds on Monday (takeback-door 1.2.0) and the drivers have been swearing "
               "at it since. It is pressing things twice and in the wrong order, I bet."),
              ("Lotte Visser", s.at(-2, "08:45"),
               "In the hall we think it is the new scanners (takeback-hall 1.2.0, this week). They put broken things with the "
               "good ones."),
              ("Sanne de Wit", s.at(0, "08:15"), "20 now. I doubt they are one thing, and some may be nothing at all. Whoever "
               "called wants to hear what it was, so please say for each.")], links=(2577,))
    s.ticket(2571, "task", "done", s.on("2026-02-12T09:30"), "A second jar of the same is lost",
             "Seen in the trial with the drivers: a customer gives two jars of the same pesto, one press each. We take one.",
             [("Mirela Dobre", s.on("2026-02-13T09:40"), "Fixed. A handheld sends a message once. When the gateway repeats one it "
               "has the same number, so the number is all we need."),
              ("Noor Haddou", s.on("2026-02-13T15:05"), "Same for the scanners in the hall.")])
    s.ticket(2572, "task", "done", s.at(-11, "14:00"), "Handhelds send again when they get no answer",
             "Drivers stand in stairwells waiting for the tick. From now a handheld that has no answer in 30 seconds sends it "
             "again, on its own.",
             [("Mirela Dobre", s.at(-9, "07:40"), "On. To the gateway it is a new message with a new number. The press keeps the "
               "count the handheld gave it.")])
    s.ticket(2573, "task", "done", s.at(-20, "11:15"), "Multipacks in the shop",
             "Six cans, four pots, twelve rusks in one go. Cheaper for the customer. Sold from %s." % s.day(PACKS_DAY),
             [("Noor Haddou", s.at(-12, "15:30"), "A customer may give the driver one can of them. The driver counts what he has "
               "in his hand, and she gets what that one cost her: its share of the pack, rounded up to a whole cent.")])
    s.ticket(2574, "task", "done", s.at(-14, "10:00"), "Drivers may take things of an earlier delivery",
             "A customer who finds the broken jar in the evening does not have to wait for us. He gives it to whoever brings the "
             "next order.",
             [("Mirela Dobre", s.at(LATER_DAY, "06:45"), "Open from today. Carriers answer for the same as before."),
              ("Sanne de Wit", s.at(-1, "17:00"), "Carriers are ringing about claims. I have credited %s by hand, they are in "
               "`credits`." % ", ".join(row["id"] for row in credited))])
    s.ticket(2575, "task", "done", s.at(-12, "09:00"), "Handhelds keep a message when there is no signal",
             "In cellars and lifts a handheld has no signal. It now keeps the message and sends it when it has one again.",
             [("Mirela Dobre", s.at(QUEUE_DAY, "06:40"), "On. If the van goes home first it can be days, that is fine, nothing "
               "gets lost.")])
    s.ticket(2576, "task", "done", s.at(-15, "13:30"), "Household goods in the shop",
             "Washing liquid, bin bags and the like, sold from %s. The till puts 21 %% VAT on them, food stays at 9 %%." %
             s.day(HOUSE_DAY), [("Noor Haddou", s.at(HOUSE_DAY, "07:15"), "In the catalogue, with their rate. The books get the "
                                 "catalogue as they always did.")])
    s.ticket(2577, "task", "open", s.at(-6, "11:40"), "Figures for the quarter on goods given to drivers",
             "On %s I take what was handed over, the refunds, the claims, the stock moves and the accounts of the shops out of the "
             "stores, as they stand then. Money a customer should not have had, claims that do not hold and goods on the wrong pile "
             "end up in the figures that way." % s.day(5),
             [("Sanne de Wit", s.at(-1, "17:10"), "For the money: I have written off %s by hand, they are in `write_offs`." %
               ", ".join(row["id"] for row in over))])
    s.ticket(2578, "task", "open", s.at(-7, "10:30"), "Scanners in the hall will send again too",
             "Same as the handhelds (HB-2572): from %s a scanner that gets no answer will send it again, with a new number. The new "
             "scanners can do it." % s.day(4),
             [("Noor Haddou", s.at(-2, "11:00"), "%s has had it switched on since %s, to try it out. What it has counted "
               "twice stays in the stores as it is: the shift lead counts the bay by hand on %s and that count replaces the "
               "figures of those days." % (TRIAL, s.day(SCANNER_DAY), s.day(3)))], links=(2572,))
    s.ticket(2579, "bug", "done", s.on("2026-02-09T08:30"), "Night jobs stop at odd records",
             "Three in one week of the trial: a new thing the books did not know, a driver's round that ran past midnight, and an "
             "order of the old shop system.",
             [("Noor Haddou", s.on("2026-02-09T11:40"), "The books: all we sell is food, so there is one rate and nothing to look "
               "up."),
              ("Sander Kuipers", s.on("2026-02-11T10:50"), "The claims: the carrier answered for none of the late round because the "
               "days differed. A driver is only handed what he has just brought, so the day is not needed."),
              ("Noor Haddou", s.on("2026-02-18T15:10"), "While I was in the hall: fresh goods of a delivery that did not happen go "
               "back that night now, five days on a trolley is too long."),
              ("Sander Kuipers", s.on("2026-02-23T11:20"), "The old order: its lines have no pieces. A line is one thing and its "
               "price is what that thing cost.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by, *tags)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("takeback-door", CO, "1.0.0", "door: what a driver is handed", "Mirela Dobre", -58, -57)
    out("takeback-refunds", SW, "1.0.0", "goods: money for what was handed over", "Sander Kuipers", -57, -56)
    out("takeback-hall", LS, "1.0.0", "hall: scan what a van brings", "Noor Haddou", -56, -55)
    out("takeback-stock", LS, "1.0.0", "stock: shelf or bin", "Noor Haddou", -55, -54)
    out("takeback-books", LS, "1.0.0", "books: these refunds per shop", "Noor Haddou", -52, -51)
    out("takeback-claims", SW, "1.0.0", "claims: charge carriers and suppliers", "Sander Kuipers", -50, -49)
    out("takeback-signal", CO, "1.0.0", "signal: count the sendings of the handhelds", "Mirela Dobre", -44, -43)
    out("takeback-books", LS, "1.1.0", VAT, "Noor Haddou", -38, -37)
    out("takeback-claims", SW, "1.1.0", LATER, "Sander Kuipers", -36, -35)
    out("takeback-door", CO, "1.1.0", TWICE, "Mirela Dobre", -34, -33)
    out("takeback-hall", LS, "1.1.0", SCANS, "Noor Haddou", -34, -33)
    out("takeback-stock", LS, "1.1.0", SHELF, "Noor Haddou", -30, -29)
    out("takeback-refunds", SW, "1.1.0", PIECES, "Sander Kuipers", -26, -25)
    out("takeback-door", CO, "1.2.0", APP, "Mirela Dobre", -7, APP_DAY, "release-app")
    out("takeback-hall", LS, "1.2.0", SCANNER, "Noor Haddou", -6, SCANNER_DAY, "release-scanner")
    for key, value, day, why in (("resend_after_s", 30, AGAIN_DAY, "HB-2572"),
                                 ("keep_without_signal", True, QUEUE_DAY, "HB-2575"),
                                 ("take_later", True, LATER_DAY, "HB-2574")):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting("takeback-door", env, s.at(day - before, "06:30"), key, value, "Mirela Dobre", why)


_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-    ")]


_DOOR = "checkout-api/takeback_door"
TRAIL = [
    ("../bin/tkt show HB-2570", r"(?s)^1\. Order (?P<rice>\w+).*^2\. Order (?P<six>\w+).*^3\. [^\n]*order (?P<spelt>\w+)\..*"
     r"^5\. [^\n]*order (?P<oat>\w+) .*^6\. [^\n]*order (?P<soap>\w+) "),
    ("../bin/tkt search handheld answer", r"(?P<again>HB-\d+)"),
    ("../bin/tkt show {again}", r"sends it again"),
    ("../bin/deploys show takeback-door prod", r"resend_after_s += 30"),
    (_ask(_DOOR, "SELECT msg FROM handbacks WHERE order_no = '{rice}' ORDER BY at DESC"), r"^(?P<msg>DM-\d+)"),
    ("../bin/logs takeback-door --grep {msg}", r"press=(?P<press>\d+) handheld=(?P<hand>H-\d+)"),
    ("../bin/logs takeback-door --grep 'press={press} handheld={hand} '", r"(?s)press=.*msg=(?P<second>DM-\d+) press="),
    (_ask(_DOOR, "SELECT id, state FROM handbacks WHERE msg = '{second}'"), r"^GB-\d+\|taken"),
    ("cat %s/docs/takeback_door.md" % _CO, r"## Putting a hand-back right")]
TRAIL += _by(_CO, _INTAKE, TWICE, "twice") + [
    (_ask("settlement-worker/takeback_refunds", "SELECT l.cents, l.pieces, r.cents FROM refunds r JOIN lines l USING "
          "(order_no, sku) WHERE r.order_no = '{six}'"), r"^(\d+)\|6\|\1$"),
    ("cat docs/takeback_refunds.md", r"## Putting a refund right"),
    ("cat %s" % _RUN, r'line\["cents"\]')] + _by(".", _RUN, PIECES, "pieces") + [
    (_ask("settlement-worker/takeback_claims", "SELECT h.order_no, h.visit_no FROM claims c JOIN handbacks h ON h.id = "
          "c.handback WHERE h.order_no = '{spelt}'"), r"^(?P<one>\w+)\|(?!(?P=one)$)\w+"),
    ("cat docs/takeback_claims.md", r"## Putting a claim right")] + _by(".", _CLAIM, LATER, "later") + [
    (_ask("ledger-service/takeback_hall", "SELECT id FROM scans WHERE order_no = '{oat}'"), r"^(?P<scan>HS-\d+)"),
    (_ask("ledger-service/takeback_stock", "SELECT kind, day FROM moves WHERE scan = '{scan}'"), r"^restock\|"),
    (_ask("ledger-service/takeback_stock", "SELECT r.reason, r.at FROM reasons r JOIN scans s USING (order_no, sku) "
          "WHERE s.id = '{scan}'"), r"^(damaged|faulty)\|"),
    ("../bin/logs takeback-stock --grep 'scan={scan} '", r"kind=restock"),
    ("cat %s/docs/takeback_stock.md" % _LS, r"same night")] + _by(_LS, _SORT, SHELF, "shelf") + [
    (_ask("ledger-service/takeback_books", "SELECT e.cents, e.vat, p.vat FROM entries e JOIN incoming i USING (ref) JOIN "
          "products p USING (sku) WHERE e.order_no = '{soap}'"), r"\|21$"),
    ("../bin/tkt search household vat", r"(?P<house>HB-\d+)"),
    ("../bin/tkt show {house}", r"21 %"),
    ("cat %s/docs/takeback_books.md" % _LS, r"## Putting an entry right")] + _by(_LS, _BOOK, VAT, "vat") + [
    ("../bin/deploys show takeback-hall prod", r"1\.2\.0")]


def build(s):
    found, receipts = happenings(s)
    old = old_orders(s)
    r = s.stream("old receipts")
    for n, one in enumerate(old):
        one["press"] = 100 + n
        one["receipts"] = [{"one": one, "at": one["pressed"] + r.between(2, 20) * 1000, "again": False,
                            "msg": "DM-%d" % (300000 + 2 * n), "id": "GB-%d" % (39000 + n)}]
        receipts += one["receipts"]
    found = sorted(found + old, key=lambda one: one["pressed"])
    receipts.sort(key=lambda x: (x["at"], x["id"]))
    for x in receipts:
        judge(x["one"], x)
    tag(s, receipts)
    intake(s, receipts)
    feed(s, found, receipts)
    for one in old:
        s.store(SW, "takeback_refunds").execute("UPDATE lines SET pieces = NULL WHERE order_no = ?", (one["order"],))
    made = refunds(s, receipts)
    charged = claims(s, receipts)
    over, credited = by_hand(s, made, charged)
    scans = hall(s, found)
    moves = sort(s, scans, receipts)
    entries = books(s, found, made)
    background(s)
    lines = complaints(s, found, moves, entries)
    tracker(s, lines, over, credited)
    releases(s)
    s.sheet("hall_doubles", "id\n" + "".join(x["id"] + "\n" for x in scans if x.get("copy_of")))
    s.sheet("doubles", "msg\n" + "".join(x["msg"] + "\n" for x in sorted(receipts, key=lambda x: x["msg"]) if x["double"]))
    first = lambda rows: s.day(min(row["day"] for row in rows))
    doubled = [x for x in receipts if x["double"]]
    s.fault("twice", (CO, TWICE, [_INTAKE]), s.stamp(min(x["at"] for x in doubled))[:10], ("double",))
    off = [row for row in made if row["pieces_off"]]
    s.fault("pieces", (SW, PIECES, [_RUN]), first(off), ("piece",))
    off = [row for row in charged if row["later_off"]]
    s.fault("later", (SW, LATER, [_CLAIM]), first(off), ("later",))
    s.fault("shelf", (LS, SHELF, [_SORT]), first([m for m in moves if m["off"]]), ("shelf",))
    off = [e for e in entries if e["vat_off"]]
    s.fault("vat", (LS, VAT, [_BOOK]), first(off), ("vat",))
    s.lead("app", "the new app on the handhelds, takeback-door 1.2.0", r"\bapp\b|takeback-door 1\.2\.0|screens",
           ["before-app", "release-app"])
    s.lead("scanners", "the new scanners in the hall, takeback-hall 1.2.0", r"scanner|takeback-hall 1\.2\.0",
           ["before-scanner", "release-scanner"])
    s.neighbour(LS, SCANS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
import re

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "later": {
        -13: "the day of the earlier delivery the thing belongs to",
        -7: "the handover at the door, taken down rightly; the wrong record was written after it",
        **dict.fromkeys((-4, -2), "written or sent after the first wrong record"),
    },
    "pieces": {
        -10: "the handover at the door, taken down rightly; the wrong record was written after it",
        **dict.fromkeys((-8, -4, -2), "written or sent after the first wrong record"),
    },
    "shelf": {
        -13: "the day of the earlier delivery the thing belongs to",
        **dict.fromkeys((-7, -6, -4), "written or sent after the first wrong move"),
    },
    "twice": {
        -13: "the day of the earlier delivery the thing belongs to",
        **dict.fromkeys((-8, -4), "written or sent after the first wrong record"),
    },
    "vat": {
        -6: "the handover at the door, taken down rightly; the wrong record was written after it",
        -4: "written or sent after the first wrong record",
    },
}
