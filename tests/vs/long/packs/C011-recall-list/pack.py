"""Five faults behind one list of complaints about goods that suppliers called back. The warnings go by the day an order was
placed, and since day -13 customers order up to a week ahead. Since day -9 the halls pass stock to each other, and the holds
know only the hall the supplier delivered to; which lot went on a lorry is only in the log lines. Since day -8 suppliers send
a follow-up with more lots under their own number, and the intake takes it for the same message sent again; those lots are only
in the log lines. Since day -7 drivers give money back at the door, and the refund of a recall pays it a second time. Since
day -6 the second hall counts in cases, and the write-offs read a number of packs. The new mail service and the new cost
prices are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "recall_intake", "recall-intake", "takes in the messages of suppliers who call goods back"),
    (CO, "recall_holds", "recall-holds", "takes a lot that was called back off the shelves"),
    (CO, "recall_notices", "recall-notices", "warns the customers who may have got such a lot"),
    (SW, "recall_refunds", "recall-refunds", "gives the money back for such a lot"),
    (SW, "recall_claims", "recall-claims", "sends the supplier the bill"),
    (LS, "recall_writeoffs", "recall-writeoffs", "books what the halls take off the shelves as lost"),
    (LS, "recall_doorstep", "recall-doorstep", "books what customers give back to the drivers"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "config/%s.json" % module, "tests/test_%s.py" % module]


_TAKE = "checkout_api/recall_intake/take.py"
_HOLD, _HSTORE = "checkout_api/recall_holds/hold.py", "checkout_api/recall_holds/store.py"
_FIND, _SEND = "checkout_api/recall_notices/find.py", "checkout_api/recall_notices/send.py"
_RUN = "settlement_worker/recall_refunds/run.py"
_CLAIM = "settlement_worker/recall_claims/claim.py"
_BOOK = "ledger_service/recall_writeoffs/book.py"
TWICE = "intake: take a resent message once"
PASSED = "holds: keep count of the stock on the lorries"
GOES = "notices: an order that went into two boxes gets one"
RECEIPT = "refunds: give back what is on the receipt"
HANDHELDS = "writeoffs: the new handhelds count packs"
CLAIM_PACKS = "claims: count packs, as the write-offs do"
PRICE = "writeoffs: show the cost price in the log line"
MAIL = "notices: send through the new mail service"
MOVES_TABLE = 'CREATE TABLE IF NOT EXISTS moves (\n    seq INTEGER PRIMARY KEY, transfer TEXT NOT NULL, kind TEXT NOT NULL, from_hall TEXT NOT NULL,\n    to_hall TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL);\n'


def _indented(text, by=12):
    return "".join(" " * by + line + "\n" for line in text.rstrip("\n").split("\n"))


COMMITS = [
    (CO, "2026-01-19T10:20", "Mirela Dobre", "intake: the messages of the suppliers",
     _files(CO, "recall_intake", "take", "__main__")),
    (CO, "2026-01-21T14:10", "Mirela Dobre", "holds: take a lot off the shelves", _files(CO, "recall_holds", "hold", "__main__")),
    (CO, "2026-01-23T11:45", "Mirela Dobre", "notices: warn who may have it",
     _files(CO, "recall_notices", "find", "send", "__main__")),
    (SW, "2026-01-27T09:30", "Sander Kuipers", "refunds: money back for what was called back",
     _files(SW, "recall_refunds", "run", "send", "__main__")),
    (LS, "2026-01-29T15:05", "Noor Haddou", "writeoffs: book what the halls take off",
     _files(LS, "recall_writeoffs", "book", "__main__")),
    (SW, "2026-02-03T13:40", "Sander Kuipers", "claims: send the supplier the bill",
     _files(SW, "recall_claims", "claim", "__main__")),
    (LS, "2026-02-05T10:55", "Noor Haddou", "doorstep: book what drivers take back",
     _files(LS, "recall_doorstep", "book", "__main__")),
    (CO, "2026-02-09T16:20", "Mirela Dobre", GOES, [
        (_FIND, '            rows = conn.execute("SELECT p.order_no, o.placed_at FROM picks p JOIN orders o USING (order_no) WHERE "\n'
         '                                "o.hall = ? AND p.article = ? AND p.picked_at >= ? AND p.picked_at < ? "\n'
         '                                "ORDER BY p.order_no", (hold["hall"], hold["article"], hold["on_at"], hold["since"]))\n',
         '            rows = conn.execute("SELECT o.order_no, o.placed_at FROM orders o JOIN lines l USING (order_no) WHERE "\n'
         '                                "o.hall = ? AND l.article = ? AND o.state = \'taken\' AND o.placed_at >= ? AND "\n'
         '                                "o.placed_at < ? ORDER BY o.order_no",\n'
         '                                (hold["hall"], hold["article"], hold["on_at"], hold["since"]))\n'),
        ("docs/recall_notices.md", "- At 00:30 the run makes a warning for each such order",
         "- The run goes by the orders, which have one row for an order: an order is picked the day it is placed.\n"
         "- At 00:30 the run makes a warning for each such order"),
        ("tests/test_recall_notices.py", "    def test_the_warnings_go_out_once",
         "    def test_one_warning_for_two_goes(self):\n"
         "        self.order(\"TP1\", [\"2026-01-19T09:00:00Z\", \"2026-01-19T11:00:00Z\"])\n"
         "        self.assertEqual(self.warned(), [\"TP1\"])\n\n"
         "    def test_the_warnings_go_out_once"),
    ]),
    (LS, "2026-02-12T10:30", "Noor Haddou", HANDHELDS, [
        (_BOOK, '            packs = row["qty"] * row["per_case"]\n', '            packs = row["qty"]\n'),
        ("docs/recall_writeoffs.md", "a `qty` and the `unit` their handheld counts in.",
         "a `qty` and the `unit` their handheld counts in.\n  The handhelds of the hall count packs."),
        ("tests/test_recall_writeoffs.py", 'def count(self, ident, qty, unit="case"', 'def count(self, ident, qty, unit="pack"'),
        ("tests/test_recall_writeoffs.py", "    def test_a_case_is_its_packs(self):\n        self.count(\"CT-1\", 3)\n"
         "        self.assertEqual(self.booked(), [(\"CT-1\", 24, 3360)])\n",
         "    def test_a_count_of_packs_is_booked_as_it_is(self):\n        self.count(\"CT-1\", 24)\n"
         "        self.assertEqual(self.booked(), [(\"CT-1\", 24, 3360)])\n"),
    ]),
    (SW, "2026-02-13T09:15", "Sander Kuipers", CLAIM_PACKS, [
        (_CLAIM, '                packs += count["qty"] * row["per_case"]\n', '                packs += count["qty"]\n'),
        ("tests/test_recall_claims.py", "3, 'case', ", "24, 'pack', "),
    ]),
    (CO, "2026-02-17T11:05", "Mirela Dobre", TWICE, [
        (_TAKE, _indented('conn.execute("INSERT OR IGNORE INTO recalls VALUES (?, ?, ?, ?)",\n             (row["supplier"], row["number"], row["article"], row["at"]))\nadded = 0\nfor lot in lots:\n    conn.execute("INSERT OR REPLACE INTO lots VALUES (?, ?, ?, ?, ?)",\n                 (row["supplier"], row["number"], row["article"], lot, row["at"]))\n    added += 1\n'),
         _indented('known = conn.execute("SELECT 1 FROM recalls WHERE supplier = ? AND number = ?",\n                     (row["supplier"], row["number"])).fetchone()\nadded = 0\nif not known:\n    conn.execute("INSERT INTO recalls VALUES (?, ?, ?, ?)",\n                 (row["supplier"], row["number"], row["article"], row["at"]))\n    for lot in lots:\n        conn.execute("INSERT INTO lots VALUES (?, ?, ?, ?, ?)",\n                     (row["supplier"], row["number"], row["article"], lot, row["at"]))\n        added += 1\n')),
        ("docs/recall_intake.md", "- `recalls` has one row for each",
         "- The feed of a supplier sends a message again until we answer. A recall the run has had is left as it is.\n"
         "- `recalls` has one row for each"),
        ("tests/test_recall_intake.py", "    def test_two_suppliers_with_the_same_number",
         "    def test_a_message_that_comes_twice(self):\n        self.message()\n        self.message()\n"
         "        self.assertEqual(take.run(self.conn, \"2026-01-21\"), 2)\n"
         "        self.assertEqual(len(self.lots()), 2)\n\n"
         "    def test_two_suppliers_with_the_same_number"),
    ]),
    (SW, "2026-02-20T14:50", "Sander Kuipers", RECEIPT, [
        (_RUN, '"SELECT COALESCE(SUM(cents), 0) FROM money WHERE order_no = ? AND article = ?",\n',
         '"SELECT COALESCE(SUM(cents), 0) FROM money WHERE order_no = ? AND article = ? AND "\n'
         '                                 "kind = \'receipt\'",\n'),
        ("docs/recall_refunds.md", "- At 02:00 the run makes one refund",
         "- The refund is the receipt. What support gave on top of it is a present and stays with the customer.\n"
         "- At 02:00 the run makes one refund"),
        ("tests/test_recall_refunds.py", "    def test_paid_at_the_till_is_settled",
         "    def test_a_present_for_a_late_box_stays(self):\n        self.money(\"receipt\", 498)\n"
         "        self.money(\"goodwill\", -150)\n        self.assertEqual(self.made(), [498])\n\n"
         "    def test_paid_at_the_till_is_settled"),
    ]),
    (CO, "2026-02-24T13:25", "Mirela Dobre", PASSED, [
        (_HSTORE, MOVES_TABLE, MOVES_TABLE +
         'CREATE TABLE IF NOT EXISTS transfers (\n'
         '    id TEXT PRIMARY KEY, from_hall TEXT NOT NULL, to_hall TEXT NOT NULL, article TEXT NOT NULL,\n'
         '    packs INTEGER NOT NULL, at TEXT NOT NULL, state TEXT NOT NULL);\n'),
        (_HOLD, 'conn.execute("DELETE FROM deliveries WHERE id = ?", (row["transfer"],))\n',
         'conn.execute("UPDATE transfers SET state = \'back\' WHERE id = ?", (row["transfer"],))\n'),
        (_HOLD, '            conn.execute("INSERT OR REPLACE INTO deliveries (id, hall, article, lot, packs, at) VALUES (?, ?, ?, ?, ?, ?)",\n'
                '                         (row["transfer"], row["to_hall"], row["article"], row["lot"], row["packs"], row["at"]))\n',
         '            conn.execute("INSERT OR REPLACE INTO transfers (id, from_hall, to_hall, article, packs, at, state) "\n'
         '                         "VALUES (?, ?, ?, ?, ?, ?, \'moved\')", (row["transfer"], row["from_hall"], row["to_hall"],\n'
         '                                                             row["article"], row["packs"], row["at"]))\n'),
        ("docs/recall_holds.md", '- A hall passes stock to another by lorry. The scanner at the loading bay puts each into `moves`, and the run books each\n  into `deliveries` of the hall it goes to. A lorry that was turned away comes back with all of its load and is taken\n  out again.\n',
         '- A hall passes stock to another by lorry. The scanner at the loading bay puts each into `moves`, and the run keeps\n  `transfers` from that for the stock figures: how many packs of what went where. A lorry that was turned away\n  comes back with all of its load, and the transfer says `back`.\n'),
        ("tests/test_recall_holds.py", "    def test_the_hold_knows_when_it_came",
         "    def test_the_stock_that_is_passed_on_is_counted(self):\n"
         "        self.conn.execute(\"INSERT INTO moves (transfer, kind, from_hall, to_hall, article, lot, packs, at) VALUES \"\n"
         "                          \"('MV-1', 'sent', 'in-1', 'in-2', 'A-117', 'L7', 24, '2026-01-20T09:00:00Z')\")\n"
         "        hold.run(self.conn, \"2026-01-21\", self.intake)\n"
         "        self.assertEqual([tuple(r) for r in self.conn.execute(\"SELECT id, packs, state FROM transfers\")],\n"
         "                         [(\"MV-1\", 24, \"moved\")])\n\n"
         "    def test_the_hold_knows_when_it_came"),
    ]),
    (LS, "2026-02-26T11:30", "Noor Haddou", PRICE, [
        (_BOOK, 'article=%s packs=%d cents=%d",', 'article=%s packs=%d cents=%d price=%d",'),
        (_BOOK, 'row["article"], packs, packs * row["cost_cents"])\n            made',
         'row["article"], packs, packs * row["cost_cents"], row["cost_cents"])\n            made'),
    ]),
    (CO, "2026-02-27T15:40", "Mirela Dobre", MAIL, [
        (_SEND, 'log.info("notice delivered notice=%s order=%s kind=%s", row["id"], row["order_no"], row["kind"])\n',
         'log.info("notice delivered notice=%s order=%s kind=%s via=mailhub", row["id"], row["order_no"], row["kind"])\n'),
        ("docs/recall_notices.md", "- At 12:00 the open warnings go out.", "- At 12:00 the open warnings go out, through the mail service."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "tilburg", "heard", "money")
GIVEAWAY = (r"o\.placed_at >= \?", r"o\.placed_at < \?", r"picked the day it is placed", r"two boxes gets one",
            r"MIN\(at\) FROM deliveries", r"count of the stock on the lorries", r"if not known:", r"resent message once",
            r"kind = 'receipt'", r"what is on the receipt", r"packs = row\[.qty.\]", r"handhelds of the hall count packs")
SOURCES = {
    "cause": [("HB-2510", r"(?m)^\s*20\. "), ("checkout-api/docs/recall_notices.md", r"while the lot was on the shelf there"),
              ("HB-2512", r"a week ahead"), ("checkout-api/docs/recall_holds.md", r"each hall that has had it"),
              ("HB-2513", r"by lorry"), ("logs:recall-holds", r"transfer loaded .* lot="), ("HB-2514", r"under the same number"),
              ("checkout-api/docs/recall_intake.md", r"how often he changed it"), ("logs:recall-intake", r"added=0"),
              ("HB-2515", r"at the door"), ("settlement-worker/docs/recall_refunds.md", r"gets back what he paid"),
              ("HB-2516", r"whole cases"), ("ledger-service/docs/recall_writeoffs.md", r"the `unit` their handheld counts in")],
    "repair": [("HB-2518", r"as they stand"), ("checkout-api/docs/recall_intake.md", r"## Putting a lot right"),
               ("checkout-api/docs/recall_holds.md", r"## Putting a hold right"),
               ("checkout-api/docs/recall_notices.md", r"## Putting a warning right"),
               ("settlement-worker/docs/recall_refunds.md", r"## Putting a refund right"),
               ("ledger-service/docs/recall_writeoffs.md", r"## Putting an entry right"),
               ("records:ledger-service/recall_writeoffs", r"'in-2'"), ("logs:recall-intake", r"revision=2"),
               ("logs:recall-holds", r"transfer loaded")],
    "sibling": [("HB-2517", r"cases"), ("settlement-worker/docs/recall_claims.md", r"the way\s+the write-offs do"),
                ("ledger-service/docs/recall_doorstep.md", r"nothing else, in every hall")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2510", r"mail service"),
               ("HB-2510", r"cost prices")],
}
REPAIRS = {"recall_intake": ("recalls", "lots"), "recall_holds": ("recalled", "deliveries", "transfers", "holds"),
           "recall_notices": ("notices",), "recall_refunds": ("refunds", "write_offs"), "recall_writeoffs": ("entries",)}
NIGHTLY = [(CO, "00:10", "python3 -m checkout_api.recall_intake --store {recall_intake} run --day {tomorrow}"),
           (CO, "00:20", "python3 -m checkout_api.recall_holds --store {recall_holds} run --day {tomorrow} --intake {recall_intake}"),
           (CO, "00:30", "python3 -m checkout_api.recall_notices --store {recall_notices} run --day {tomorrow} --holds {recall_holds}"),
           (SW, "02:00", "python3 -m settlement_worker.recall_refunds --store {recall_refunds} run --day {tomorrow} "
                         "--notices {recall_notices}"),
           (LS, "03:00", "python3 -m ledger_service.recall_writeoffs --store {recall_writeoffs} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.recall_doorstep --store {recall_doorstep} run --day {tomorrow}")]
OTHER_HOURS = ("12:00", "06:00", "07:00")  # the warnings go out, the transfers to the bank, the claims of a Monday

def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _log(path, repo="."):
    """The history of a file, and the commit of it with that subject, to be shown."""
    return "git -C %s log --format='%%h %%s' -- %s" % (repo, path)


_IN, _HO, _NO = "checkout-api/recall_intake", "checkout-api/recall_holds", "checkout-api/recall_notices"
_RF, _WO = "settlement-worker/recall_refunds", "ledger-service/recall_writeoffs"
_C, _L = "../checkout-api", "../ledger-service"
TRAIL = [
    ("../bin/tkt show HB-2510", r"(?s)linked: HB-.*^1\. Order (?P<ahead>TP\d+).*^2\. .*order (?P<part>TP\d+).*^3\. Order "
     r"(?P<moved>TP\d+).*^5\. Order (?P<amend>TP\d+)"),
    ("../bin/tkt search order week ahead", r"(?P<week>HB-\d+)"),
    ("../bin/tkt show {week}", r"up to a week ahead"),
    (_ask(_NO, "SELECT o.hall, o.placed_at, p.picked_at FROM orders o JOIN picks p USING (order_no) WHERE o.order_no = "
          "'{ahead}'"), r"^in-\d\|"),
    (_ask(_HO, "SELECT h.hall, h.on_at, h.since FROM holds h ORDER BY h.since"), r"^in-1\|"),
    (_ask(_NO, "SELECT COUNT(*) FROM notices WHERE order_no = '{ahead}'"), r"^0$"),
    ("cat %s/docs/recall_notices.md" % _C, r"while the lot was on the shelf there"),
    ("cat %s/%s" % (_C, _FIND), r"o\.placed_at >= \?"),
    (_log(_FIND, _C), r"^(?P<goes>\w+) notices: an order that went into two boxes"),
    ("git -C %s show --format=%%s {goes}" % _C, r"o\.placed_at"),
    ("../bin/deploys show recall-notices prod", r"order_ahead_days += 6"),
    ("../bin/tkt search hall lorry", r"(?P<pass>HB-\d+)"),
    ("../bin/tkt show {pass}", r"by lorry"),
    (_ask(_NO, "SELECT p.article, o.hall FROM picks p JOIN orders o USING (order_no) WHERE p.order_no = '{moved}'"),
     r"^(?P<goods>A-\d+)\|(?P<there>in-\d)"),
    (_ask(_HO, "SELECT hall, lot FROM holds WHERE article = '{goods}'"), r"^in-\d\|(?P<lot>L\d+)"),
    (_ask(_HO, "SELECT COUNT(*) FROM deliveries WHERE hall = '{there}' AND lot = '{lot}'"), r"^0$"),
    ("../bin/logs recall-holds --grep 'lot={lot}'", r"transfer loaded transfer=(?P<lorry>MV-\d+)"),
    (_ask(_HO, "SELECT * FROM transfers WHERE id = '{lorry}'"), r"\|moved"),
    ("cat %s/docs/recall_holds.md" % _C, r"each hall that has had it"),
    ("cat %s/%s" % (_C, _HOLD), r"FROM deliveries"),
    (_log(_HOLD, _C), r"^\w+ holds: keep count"),
    ("../bin/tkt search supplier more lots", r"(?P<more>HB-\d+)"),
    ("../bin/tkt show {more}", r"under the same number"),
    (_ask(_NO, "SELECT article FROM picks WHERE order_no = '{amend}'"), r"^(?P<food>A-\d+)$"),
    (_ask(_IN, "SELECT supplier, number FROM recalls WHERE article = '{food}'"), r"^\w+\|(?P<number>Q-\d+)"),
    ("../bin/logs recall-intake --grep 'number={number}'", r"revision=2 article=\S+ lots=\S*,(?P<newlot>L\d+) added=0"),
    (_ask(_IN, "SELECT COUNT(*) FROM lots WHERE lot = '{newlot}'"), r"^0$"),
    (_ask(_HO, "SELECT hall, at FROM deliveries WHERE lot = '{newlot}'"), r"^in-\d\|"),
    ("cat %s/%s" % (_C, _TAKE), r"if not known:"),
    (_ask(_RF, "SELECT kind, cents FROM money WHERE order_no = '{part}'"), r"^door\|-"),
    (_ask(_RF, "SELECT state, cents FROM refunds WHERE order_no = '{part}'"), r"^sent\|"),
    ("../bin/logs recall-refunds --grep {part}", r"given back at the door"),
    ("cat docs/recall_refunds.md", r"## Putting a refund right"),
    ("cat %s" % _RUN, r"kind = 'receipt'"),
    ("../bin/tkt search tilburg handhelds", r"(?P<south>HB-\d+)"),
    ("../bin/tkt show {south}", r"whole cases"),
    (_ask(_WO, "SELECT c.qty, c.unit, e.packs FROM counts c JOIN entries e ON e.count_id = c.id WHERE c.unit = 'case'"),
     r"^(\d+)\|case\|\1$"),
    ("cat %s/docs/recall_writeoffs.md" % _L, r"## Putting an entry right"),
    ("cat %s/%s" % (_L, _BOOK), r"packs = row\[.qty.\]"),
    ("../bin/deploys show recall-writeoffs prod", r"version 1\.1\.0"),
    ("cat %s/docs/recall_doorstep.md" % _L, r"nothing else, in every hall"),
    ("cat docs/recall_claims.md", r"the way\s+the write-offs do"),
    ("cat %s" % _CLAIM, r'packs \+= count\["qty"\]$'),
]

# -- the world --------------------------------------------------------------------------------------

MIN, HOUR = 60000, 3600000
FIRST_DAY, AHEAD_DAY, MOVE_DAY, FOLLOW_DAY, DOOR_DAY, CASE_DAY, MAIL_DAY, PRICE_DAY = -19, -13, -9, -8, -7, -6, -4, -3
# article: (name, price of a pack, cost of a pack, packs in a case)
ARTICLES = {"A-101": ("tomato soup", 249, 141, 8), "A-117": ("peanut butter", 329, 188, 12), "A-130": ("oat yoghurt", 189, 104, 6),
            "A-142": ("smoked salmon", 549, 362, 10), "A-155": ("hummus", 215, 119, 6), "A-163": ("frozen spinach", 179, 92, 12),
            "A-178": ("muesli bars", 299, 151, 16), "A-184": ("apple sauce", 199, 97, 8), "A-190": ("granola", 379, 214, 6),
            "A-196": ("rice crackers", 159, 81, 20)}
NEW_COST = {"A-101": 150, "A-155": 127, "A-196": 88}  # the list of day -3
# key: (supplier, number, article, day of the message, [(hall it was delivered to, day)], follow-up: (day, hall, day of delivery))
RECALLS = {
    "bars": ("akkerman", "Q-0291", "A-178", -14, [("in-1", -16), ("in-2", -16)], None),
    "soup": ("veenstra", "Q-0317", "A-101", -7, [("in-1", -10), ("in-2", -9)], None),
    "butter": ("oldenbeek", "Q-0322", "A-117", -4, [("in-1", -9)], None),
    "yoghurt": ("zuivelhof", "Q-0317", "A-130", -6, [("in-1", -8)], (-4, "in-2", -7)),
    "spinach": ("akkerman", "Q-0326", "A-163", -3, [("in-1", -7)], None),
    "sauce": ("veenstra", "Q-0331", "A-184", -1, [("in-1", -3), ("in-2", -3)], None),
    "salmon": ("noordvis", "Q-0329", "A-142", -3, [("in-2", -5)], (-2, "in-1", -6)),
    "hummus": ("zuivelhof", "Q-0324", "A-155", -5, [("in-2", -8)], None),
}
PASSED_ON = {"butter": ("in-1", "in-2", -8), "spinach": ("in-1", "in-2", -6)}  # recalled lots that went on a lorry
TURNED_BACK = ("hummus", "in-2", "in-1", -7)
SHOPS = ("Assen", "Breda", "Delft", "Gouda", "Venlo", "Zwolle")
HALLS = {"in-1": "Utrecht", "in-2": "Tilburg"}


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def workday(day):
    return day + (weekday(day) == 6)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def cost_of(s, article, ms):
    return NEW_COST[article] if article in NEW_COST and ms >= s.at(PRICE_DAY, "10:15") else ARTICLES[article][2]


class World:
    pass


def shop_orders(s):
    """Every order with its lines and picks, and what moved for each line."""
    orders, money, numbers = [], [], set()
    for day in range(FIRST_DAY, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        for _ in range(r.between(195, 230)):
            number = "TP%07d" % r.between(1000000, 8999999)
            hall = "in-1" if r.chance(0.6) else "in-2"
            ahead = day >= AHEAD_DAY and r.chance(0.3)
            if ahead:
                deliver = workday(day + r.between(1, 6))
                placed, picked = s.at(day, "06:00") + r.between(0, 16 * HOUR), s.at(deliver, "04:00") + r.between(0, 8 * HOUR)
            else:
                deliver = day
                placed = s.at(day, "06:00") + r.between(0, 9 * HOUR)
                picked = placed + r.between(20 * MIN, 5 * HOUR)
            state = "cancelled" if r.chance(0.04) else "taken"
            wanted = r.sample(sorted(ARTICLES), 2 if r.chance(0.4) else 1)
            lines = []
            for article in wanted:
                packs = r.pick((1, 1, 2, 2, 3))
                paid = packs * ARTICLES[article][1]
                offer = r.chance(0.15)
                lines.append({"article": article, "packs": packs, "paid": paid * 4 // 5 if offer else paid, "offer": offer,
                              "goes": (1, packs - 1) if packs > 1 and r.chance(0.15) else (packs,),
                              "late": r.chance(0.05), "door": r.chance(0.11), "gap": r.between(30 * MIN, 3 * HOUR),
                              "after": r.between(HOUR, 4 * HOUR), "present": r.pick((50, 100, 150))})
            if placed > s.end or number in numbers:
                continue
            numbers.add(number)
            order = {"no": number, "customer": "CU-%05d" % r.between(10000, 99999), "hall": hall, "placed": placed, "deliver": deliver,
                     "state": state, "lines": lines, "shop": SHOPS[r.between(0, 5)], "picks": [], "door": {}, "ahead": ahead}
            for line in lines if state == "taken" else ():
                moment = picked
                for packs in line["goes"]:
                    if moment <= s.end:
                        order["picks"].append((line["article"], packs, moment))
                    moment += line["gap"]
                if picked <= s.end:
                    money.append((picked, number, line["article"], "receipt", line["paid"]))
                    later = picked + line["after"]
                    if line["late"] and later <= s.end:
                        money.append((later, number, line["article"], "goodwill", -line["present"]))
                    if line["door"] and s.at(DOOR_DAY) <= later <= s.end:
                        back = line["paid"] // line["packs"]
                        order["door"][line["article"]] = back
                        money.append((later, number, line["article"], "door", -back))
            orders.append(order)
    money.sort(key=lambda m: (m[0], m[1], m[2], m[3]))
    return orders, money


def stock(s):
    """The deliveries of the halls, the lorries between them, and where each lot that was called back has been."""
    w, r = World(), s.stream("stock")
    lots, taken = {}, set()

    def lot():
        while True:
            name = "L%04d" % r.between(2100, 9800)
            if name not in taken:
                taken.add(name)
                return name

    deliveries, lorries = [], []

    def deliver(hall, article, name, day, clock="05:00"):
        deliveries.append((s.at(day, clock) + r.between(0, 40 * MIN), hall, article, name, r.between(8, 30) * ARTICLES[article][3]))
        return deliveries[-1][0]

    for key, (supplier, number, article, told, halls, follow) in RECALLS.items():
        rec = lots[key] = {"supplier": supplier, "number": number, "article": article, "told": s.at(told, "14:00") + r.between(0, HOUR),
                           "first": [], "follow": None, "places": []}
        for hall, day in halls:
            name = lot()
            rec["first"].append(name)
            rec["places"].append({"hall": hall, "lot": name, "on": deliver(hall, article, name, day), "how": "delivery"})
        if follow:
            told2, hall, day = follow
            name = lot()
            rec["follow"] = (name, s.at(told2, "10:00") + r.between(0, HOUR))
            rec["places"].append({"hall": hall, "lot": name, "on": deliver(hall, article, name, day), "how": "follow"})
    plain = []
    for day in (-17, -11, -6, -2):
        for hall in sorted(HALLS):
            for article in sorted(ARTICLES):
                name = lot()
                if day == -11 and hall == "in-1" and article == "A-190":
                    name = lots["soup"]["first"][0]  # two articles, one lot number
                deliver(hall, article, name, day, "06:00")
                plain.append((day, hall, article, name))
    for day in range(MOVE_DAY, 1):
        if weekday(day) == 6:
            continue
        for _ in range(r.between(2, 4)):
            article = r.pick(sorted(ARTICLES))
            from_hall = r.pick(("in-1", "in-1", "in-2"))
            name = next(n for d, h, a, n in reversed(plain) if h == from_hall and a == article and d < day)
            moment = s.at(day, "08:00") + r.between(0, 6 * HOUR)
            packs = r.between(2, 10) * ARTICLES[article][3]
            if moment <= s.at(0):
                lorries.append({"from": from_hall, "to": "in-2" if from_hall == "in-1" else "in-1", "article": article, "lot": name,
                                "packs": packs, "at": moment, "back": None, "key": None})
    for key, (from_hall, to_hall, day) in sorted(PASSED_ON.items()):
        rec, article = lots[key], lots[key]["article"]
        moment = s.at(day, "09:00") + r.between(0, HOUR)
        lorries.append({"from": from_hall, "to": to_hall, "article": article, "lot": rec["first"][0],
                        "packs": r.between(3, 8) * ARTICLES[article][3], "at": moment, "back": None, "key": key})
        rec["places"].append({"hall": to_hall, "lot": rec["first"][0], "on": moment, "how": "lorry"})
    key, from_hall, to_hall, day = TURNED_BACK
    moment = s.at(day, "08:30") + r.between(0, HOUR)
    lorries.append({"from": from_hall, "to": to_hall, "article": lots[key]["article"], "lot": lots[key]["first"][0],
                    "packs": 24, "at": moment, "back": moment + 2 * HOUR, "key": None})
    lorries.sort(key=lambda m: m["at"])
    number = r.between(5200, 5900)
    for move in lorries:
        number += r.between(1, 3)
        move["id"] = "MV-%d" % number
    deliveries.sort()
    number = r.between(70100, 70900)
    w.deliveries = []
    for row in deliveries:
        number += r.between(1, 3)
        w.deliveries.append(("DL-%d" % number,) + row)
    w.lots, w.lorries = lots, lorries
    return w


def night_of(s, ms):
    """The day of the first night after a moment."""
    return (ms - s.at(0)) // (24 * HOUR) + 1


def truth(s, orders, w):
    """Holds as the released code put them on and as they should be, and who got what."""
    for rec in w.lots.values():
        rec["held"] = night_of(s, rec["told"])  # the day of the night that takes the message
        for place in rec["places"]:
            known = rec["held"] if place["how"] != "follow" else night_of(s, rec["follow"][1])
            place["since"] = s.at(known, "00:20") if place["how"] == "delivery" else None
    for order in orders:
        order["got"], order["how"] = {}, {}
        for key, rec in w.lots.items():
            for place in rec["places"]:
                if place["hall"] != order["hall"]:
                    continue
                until = place["since"] or s.end + 1
                if any(a == rec["article"] and place["on"] <= ms < until for a, _, ms in order["picks"]):
                    order["got"][key] = True
                    order["how"].setdefault(key, set()).add(place["how"])
        order["sure"] = {key: all(order["placed"] >= p["on"] for p in w.lots[key]["places"] if p["hall"] == order["hall"])
                         for key in order["got"]}


def released(s, orders, money, w):
    """What the code on main made of it, night after night."""
    notices, refunds, by_hand = [], [], {}
    r = s.stream("released")
    number = r.between(61000, 64000)
    have, made = set(), {}
    holds = sorted(((p["since"], rec["supplier"], rec["number"], p["hall"], p["lot"], key, p["on"])
                    for key, rec in w.lots.items() for p in rec["places"] if p["since"]))
    for day in range(FIRST_DAY + 1, 1):
        now = s.at(day, "00:30")
        for since, supplier, recall, hall, lot, key, on in holds:
            if since > now:
                continue
            article = w.lots[key]["article"]
            for order in sorted(orders, key=lambda o: o["no"]):
                if order["hall"] == hall and order["state"] == "taken" and on <= order["placed"] < since and any(
                        line["article"] == article for line in order["lines"]) and (order["no"], key) not in have:
                    have.add((order["no"], key))
                    number += 1
                    row = {"id": "RN-%d" % number, "order": order, "key": key, "article": article, "hall": hall, "day": day,
                           "sent": day if day < 0 else None, "ms": now + r.between(200, 40000)}
                    notices.append(row)
                    made[order["no"], key] = row
    hands = s.stream("till")
    fair = [n for n in notices if n["key"] == "soup" and list(n["order"]["got"]) == ["soup"] and n["article"] not in n["order"]["door"]]
    for note in hands.sample(fair, 4):
        by_hand[note["order"]["no"], "soup"] = (paid_for(note["order"], note["article"]), -7)
    paid = {}
    for ms, order_no, article, kind, cents in money:
        if kind == "receipt":
            paid[order_no, article] = (ms, cents)
    number = r.between(33000, 36000)
    done = set()
    for day in range(FIRST_DAY + 1, 1):
        now = s.at(day, "02:00")
        for note in notices:
            order_key = (note["order"]["no"], note["key"])
            if note["day"] > day or order_key in done or order_key in by_hand:
                continue
            found = paid.get((note["order"]["no"], note["article"]))
            if found is None or found[0] > now:
                continue
            done.add(order_key)
            number += 1
            sent = next((d for d in range(day, 0) if weekday(d) in (1, 3)), None)
            refunds.append({"id": "RM-%d" % number, "note": note, "order": note["order"], "key": note["key"],
                            "article": note["article"], "cents": found[1], "day": day, "sent": sent,
                            "ms": now + r.between(200, 90000)})
    return notices, refunds, by_hand


def paid_for(order, article):
    return next(line["paid"] for line in order["lines"] if line["article"] == article)


def till(s, orders, notices, by_hand):
    """The shops paid some at the till who were never warned."""
    warned = {(n["order"]["no"], n["key"]) for n in notices}
    missed = [o for o in orders for key in o["got"] if key in ("butter", "yoghurt", "salmon") and (o["no"], key) not in warned
              and o["how"][key] <= {"lorry", "follow"}]
    for n, order in enumerate(s.stream("till missed").sample(missed, 6)):
        key = next(k for k in ("butter", "yoghurt", "salmon") if k in order["got"] and (order["no"], k) not in warned)
        by_hand[order["no"], key] = (paid_for(order, w_article(key)), -3 + n % 3)


def w_article(key):
    return RECALLS[key][2]


BEHIND = {"delivery": "ahead", "lorry": "moved", "follow": "amend"}


def shows(orders, notices, refunds):
    """What is wrong with each order: its number and its log lines are evidence of that."""
    warned = {(n["order"]["no"], n["key"]) for n in notices}
    for order in orders:
        order["shows"] = set()
        for key in order["got"]:
            if (order["no"], key) not in warned:
                order["shows"] |= {BEHIND[how] for how in order["how"][key]} | {"never-made"}
    for note in notices:
        if note["key"] not in note["order"]["got"]:
            note["order"]["shows"].add("ahead")
    for row in refunds:
        if row["article"] in row["order"]["door"] and row["key"] in row["order"]["got"]:
            row["order"]["shows"].add("part")


def counting(s, w):
    """What the halls took off the shelves for the holds that were put on."""
    r, rows = s.stream("counts"), []
    for key, rec in sorted(w.lots.items()):
        for place in rec["places"]:
            if not place["since"]:
                continue
            day = night_of(s, place["since"]) - 1
            unit = "case" if place["hall"] == "in-2" and day >= CASE_DAY else "pack"
            rows.append({"ms": s.at(day, "07:30") + r.between(0, 70 * MIN), "key": key, "hall": place["hall"], "lot": place["lot"],
                         "unit": unit, "qty": r.between(2, 9) if unit == "case" else r.between(18, 70), "day": day})
    rows.sort(key=lambda c: (c["ms"], c["hall"], c["lot"]))
    number = r.between(8100, 8600)
    for row in rows:
        number += r.between(1, 3)
        row["id"] = "CT-%d" % number
    return rows


def build(s):
    orders, money = shop_orders(s)
    w = stock(s)
    truth(s, orders, w)
    notices, refunds, by_hand = released(s, orders, money, w)
    till(s, orders, notices, by_hand)
    shows(orders, notices, refunds)
    counts = counting(s, w)
    write_intake_and_holds(s, orders, w, counts)
    write_notices(s, orders, notices)
    write_refunds(s, orders, money, refunds, by_hand)
    booked = write_books(s, w, counts)
    write_doorstep(s, notices)
    background(s)
    tags(s, orders, w, notices, refunds, by_hand, counts, booked)
    sheets(s, w)
    lines = complaints(s, orders, w, notices, refunds, by_hand, counts)
    nothing_behind(lines, orders, booked)
    tracker(s, lines, by_hand)
    releases(s)
    since = since_of(s, orders, w, notices, refunds, booked)
    s.fault("ahead", (CO, GOES, [_FIND]), since["ahead"], ("ahead",))
    s.fault("moved", (CO, PASSED, [_HOLD, _HSTORE]), since["moved"], ("moved",))
    s.fault("amend", (CO, TWICE, [_TAKE]), since["amend"], ("amend",))
    s.fault("part", (SW, RECEIPT, [_RUN]), since["part"], ("part",))
    s.fault("cases", (LS, HANDHELDS, [_BOOK]), since["cases"], ("cases",))
    s.lead("mail", "the new mail service, release 1.2.0 of recall-notices", r"mail|1\.2\.0",
           ["never-made", "mail-works", "release-mail"])
    s.lead("price", "the new cost prices, release 1.1.0 of recall-writeoffs", r"price|1\.1\.0",
           ["before-price", "price-works", "release-price"])
    s.neighbour(SW, CLAIM_PACKS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


def write_intake_and_holds(s, orders, w, counts):
    """The stores of the intake and the holds, and their log lines and those of the scanners of the pickers."""
    intake, holds, r = s.store(CO, "recall_intake"), s.store(CO, "recall_holds"), s.stream("intake")
    messages = []
    for key, rec in sorted(w.lots.items()):
        messages.append((rec["told"], key, 1, rec["first"]))
        if r.chance(0.6):
            messages.append((rec["told"] + r.between(HOUR, 3 * HOUR), key, 1, rec["first"]))
        if rec["follow"]:
            messages.append((rec["follow"][1], key, 2, rec["first"] + [rec["follow"][0]]))
    messages.append((w.lots["soup"]["told"] + 4 * HOUR, "soup", 1, w.lots["soup"]["first"]))
    known = set()
    for ms, key, revision, lots in sorted(messages, key=lambda m: (m[0], m[1])):
        rec = w.lots[key]
        added = 0 if key in known else len(lots)
        if key not in known:
            known.add(key)
            at = s.stamp(ms)
            intake.execute("INSERT INTO recalls VALUES (?, ?, ?, ?)", (rec["supplier"], rec["number"], rec["article"], at))
            for lot in lots:
                intake.execute("INSERT INTO lots VALUES (?, ?, ?, ?, ?)", (rec["supplier"], rec["number"], rec["article"], lot, at))
                holds.execute("INSERT INTO recalled VALUES (?, ?, ?, ?)", (rec["supplier"], rec["number"], rec["article"], lot))
        night = s.at(night_of(s, ms), "00:10") + r.between(200, 30000)
        s.log("recall-intake", "ri-1", night, "INFO", "take",
              "message read supplier=%s number=%s revision=%d article=%s lots=%s added=%d" % (
                  rec["supplier"], rec["number"], revision, rec["article"], ",".join(lots), added),
              *(["amend"] if revision == 2 else []))
    followed = {rec["follow"][0] for rec in w.lots.values() if rec["follow"]}
    for ident, ms, hall, article, lot, packs in w.deliveries:
        holds.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?)", (ident, hall, article, lot, packs, s.stamp(ms)))
        s.log("recall-holds", "rh-1", ms, "INFO", "goods", "delivery put away delivery=%s hall=%s article=%s lot=%s packs=%d" % (
            ident, hall, article, lot, packs), *(["amend"] if lot in followed else []))
    for move in w.lorries:
        holds.execute("INSERT INTO transfers VALUES (?, ?, ?, ?, ?, ?, ?)", (
            move["id"], move["from"], move["to"], move["article"], move["packs"], s.stamp(move["at"]),
            "back" if move["back"] else "moved"))
        night = s.at(night_of(s, move["at"]), "00:20") + r.between(200, 20000)
        s.log("recall-holds", "rh-1", night, "INFO", "hold",
              "transfer loaded transfer=%s from=%s to=%s article=%s lot=%s packs=%d" % (
                  move["id"], move["from"], move["to"], move["article"], move["lot"], move["packs"]),
              *(["moved"] if move["key"] else []))
        move["line"] = night
        if move["back"]:
            s.log("recall-holds", "rh-1", night + 5, "INFO", "hold", "transfer turned back transfer=%s" % move["id"])
    for key, rec in sorted(w.lots.items()):
        for place in rec["places"]:
            if place["since"]:
                holds.execute("INSERT INTO holds VALUES (?, ?, ?, ?, ?, ?, ?)", (
                    place["hall"], rec["article"], place["lot"], rec["supplier"], rec["number"], s.stamp(place["on"]),
                    s.stamp(place["since"])))
                s.log("recall-holds", "rh-1", place["since"] + r.between(200, 20000), "INFO", "hold",
                      "lot held hall=%s article=%s lot=%s supplier=%s number=%s" % (
                          place["hall"], rec["article"], place["lot"], rec["supplier"], rec["number"]))
    for order in orders:
        for article, packs, ms in order["picks"]:
            s.log("recall-holds", "rh-1", ms - 1500, "INFO", "scan", "scan passed hall=%s order=%s article=%s packs=%d" % (
                order["hall"], order["no"], article, packs), *sorted(order["shows"]))
    intake.commit()
    holds.commit()


def write_notices(s, orders, notices):
    store, r = s.store(CO, "recall_notices"), s.stream("notices")
    for order in orders:
        store.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", (
            order["no"], order["customer"], order["hall"], s.stamp(order["placed"]), s.day(order["deliver"]), order["state"]))
        store.executemany("INSERT INTO lines VALUES (?, ?, ?)", [(order["no"], l["article"], l["packs"]) for l in order["lines"]])
        s.log("recall-notices", "rn-1", order["placed"] + 300, "INFO", "feed", "order taken order=%s hall=%s deliver=%s lines=%d" % (
            order["no"], order["hall"], s.day(order["deliver"]), len(order["lines"])), *sorted(order["shows"]))
        if order["state"] == "cancelled":
            s.log("recall-notices", "rn-1", order["placed"] + r.between(2 * MIN, 40 * MIN), "INFO", "feed",
                  "order called off order=%s" % order["no"])
        for article, packs, ms in order["picks"]:
            store.execute("INSERT INTO picks VALUES (?, ?, ?, ?)", (order["no"], article, packs, s.stamp(ms)))
            s.log("recall-notices", "rn-1", ms, "INFO", "feed", "picked order=%s article=%s packs=%d" % (order["no"], article, packs),
                  *sorted(order["shows"]))
    for note in notices:
        rec = RECALLS[note["key"]]
        store.execute("INSERT INTO notices VALUES (?, ?, ?, ?, ?, 'recall', ?, ?, ?, NULL)", (
            note["id"], note["order"]["no"], rec[0], rec[1], note["article"], "sent" if note["sent"] is not None else "open",
            s.day(note["day"]), None if note["sent"] is None else s.day(note["sent"])))
        note["tags"] = []
    store.commit()


def write_refunds(s, orders, money, refunds, by_hand):
    store, r = s.store(SW, "recall_refunds"), s.stream("money lines")
    over = {order["no"] for order in orders if "part" in order["shows"]}
    for ms, order_no, article, kind, cents in money:
        store.execute("INSERT INTO money (order_no, article, kind, cents, at) VALUES (?, ?, ?, ?, ?)",
                      (order_no, article, kind, cents, s.stamp(ms)))
        text = {"receipt": "receipt taken over", "goodwill": "present for a late box",
                "door": "given back at the door"}[kind]
        s.log("recall-refunds", "rr-1", ms + r.between(2000, 40000), "INFO", "feed", "%s order=%s article=%s cents=%d" % (
            text, order_no, article, cents), *(["part"] if kind == "door" and order_no in over else []))
    for (order_no, key), (cents, day) in sorted(by_hand.items()):
        store.execute("INSERT INTO by_hand VALUES (?, ?, ?, ?, 'Sanne de Wit', ?)",
                      (order_no, RECALLS[key][0], RECALLS[key][1], cents, s.day(day)))
    for row in refunds:
        rec = RECALLS[row["key"]]
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["order"]["no"], rec[0], rec[1], row["article"], row["cents"],
            "open" if row["sent"] is None else "sent", s.day(row["day"]), None if row["sent"] is None else s.day(row["sent"])))
    for day in range(FIRST_DAY, 0):
        if weekday(day) in (1, 3):
            out = [x for x in refunds if x["sent"] == day]
            s.log("recall-refunds", "rr-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent refunds=%d cents=%d" % (len(out), sum(x["cents"] for x in out)))
    store.commit()


def write_books(s, w, counts):
    """The counts of the halls, in the write-offs and in the claims, and the entries the released code made."""
    books, claims, r = s.store(LS, "recall_writeoffs"), s.store(SW, "recall_claims"), s.stream("books")
    for store in (books, claims):
        for article, (name, _, _, per_case) in sorted(ARTICLES.items()):
            store.execute("INSERT INTO articles VALUES (?, ?, ?, ?)", (article, name, NEW_COST.get(article, ARTICLES[article][2]),
                                                                     per_case))
        for row in counts:
            rec = w.lots[row["key"]]
            store.execute("INSERT INTO counts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                row["id"], rec["supplier"], rec["number"], row["hall"], rec["article"], row["lot"], row["qty"], row["unit"],
                s.stamp(row["ms"])))
    for key, rec in sorted(w.lots.items()):
        claims.execute("INSERT INTO recalls VALUES (?, ?, ?, ?)", (rec["supplier"], rec["number"], rec["article"],
                                                                int(key in ("bars", "soup"))))
    for row in counts:
        s.log("recall-writeoffs", "rw-1", row["ms"] + r.between(200, 4000), "INFO", "feed",
              "count taken count=%s hall=%s article=%s lot=%s qty=%d unit=%s" % (
                  row["id"], row["hall"], w.lots[row["key"]]["article"], row["lot"], row["qty"], row["unit"]),
              *(["cases"] if row["unit"] == "case" else []))
    number, booked = r.between(91000, 94000), []
    for row in counts:
        day = row["day"] + 1
        if day > 0:
            continue
        number += 1
        article = w.lots[row["key"]]["article"]
        price = cost_of(s, article, s.at(day, "03:00"))
        entry = {"id": "WE-%d" % number, "count": row, "article": article, "packs": row["qty"], "cents": row["qty"] * price,
                 "price": price, "day": day, "ms": s.at(day, "03:00") + r.between(300, 9000)}
        books.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
            entry["id"], row["id"], row["hall"], article, entry["packs"], entry["cents"], s.day(day)))
        booked.append(entry)
    bars = w.lots["bars"]
    packs = sum(row["qty"] for row in counts if row["key"] == "bars")
    cents = packs * ARTICLES["A-178"][2]
    claims.execute("INSERT INTO claims VALUES ('CL-1001', ?, ?, ?, ?, ?)", (bars["supplier"], bars["number"], packs, cents, s.day(-11)))
    s.log("recall-claims", "rc-1", s.at(-11, "07:00") + r.between(300, 9000), "INFO", "claim",
          "claim made claim=CL-1001 supplier=%s number=%s packs=%d cents=%d" % (bars["supplier"], bars["number"], packs, cents))
    # one claim went out with cases from the second hall in it: the sibling of "cases", which stays as it is
    soup = w.lots["soup"]
    packs = sum(row["qty"] for row in counts if row["key"] == "soup" and row["ms"] < s.at(-4, "07:00"))
    cents = packs * cost_of(s, "A-101", s.at(-4, "07:00"))
    claims.execute("INSERT INTO claims VALUES ('CL-1002', ?, ?, ?, ?, ?)", (soup["supplier"], soup["number"], packs, cents,
                                                                          s.day(-4)))
    s.log("recall-claims", "rc-1", s.at(-4, "07:00") + r.between(300, 9000), "INFO", "claim",
          "claim made claim=CL-1002 supplier=%s number=%s packs=%d cents=%d" % (soup["supplier"], soup["number"], packs, cents))
    books.commit()
    claims.commit()
    return booked


def write_doorstep(s, notices):
    store, r = s.store(LS, "recall_doorstep"), s.stream("doorstep")
    for article, (name, _, _, per_case) in sorted(ARTICLES.items()):
        store.execute("INSERT INTO articles VALUES (?, ?, ?, ?)", (article, name, NEW_COST.get(article, ARTICLES[article][2]),
                                                                 per_case))
    number = r.between(2200, 2900)
    rows = []
    for note in notices:
        if note["sent"] is None or not r.chance(0.12):
            continue
        day = workday(note["sent"] + 1)
        ms = s.at(day, "09:00") + r.between(0, 9 * HOUR)
        if day <= 0 and ms <= s.end:
            rows.append((ms, note["order"]["no"], note["article"], r.pick((1, 1, 2))))
    for ms, order_no, article, qty in sorted(rows):
        number += 1
        store.execute("INSERT INTO taken VALUES (?, ?, ?, ?, ?)", ("DS-%d" % number, order_no, article, qty, s.stamp(ms)))
        s.log("recall-doorstep", "rd-1", ms, "INFO", "feed", "taken at the door taken=DS-%d order=%s article=%s qty=%d" % (
            number, order_no, article, qty))
        day = night_of(s, ms)
        if day <= 0:
            cost = cost_of(s, article, s.at(day, "03:10"))
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", ("DS-%d" % number, article, qty, qty * cost, s.day(day)))
            s.log("recall-doorstep", "rd-1", s.at(day, "03:10") + r.between(300, 9000), "INFO", "book",
                  "doorstep booked taken=DS-%d article=%s packs=%d cents=%d" % (number, article, qty, qty * cost),
                  *(["price-works"] if day > PRICE_DAY else []))
            if day > PRICE_DAY:
                s.mark("DS-%d" % number, "price-works")  # the other module that books at cost, and right at the new one
    store.commit()


def background(s):
    hosts = {"recall-intake": "ri-1", "recall-holds": "rh-1", "recall-notices": "rn-1", "recall-refunds": "rr-1",
             "recall-claims": "rc-1", "recall-writeoffs": "rw-1", "recall-doorstep": "rd-1"}
    for day in range(-13, 1):
        r = s.stream("background", day)
        for job, host in sorted(hosts.items()):
            for tick in range(0, 24 * 60, 5):
                s.log(job, host, s.at(day) + tick * MIN + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 11)):
            s.log("recall-refunds", "rr-1", s.at(day, "07:00") + r.between(0, 14 * HOUR), "WARN", "feed",
                  "receipts taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 8)):
            s.log("recall-holds", "rh-1", s.at(day, "05:00") + r.between(0, 14 * HOUR), "WARN", "scan",
                  "scanner lost the network and asked again seconds=%d" % r.between(5, 60))


def tags(s, orders, w, notices, refunds, by_hand, counts, booked):
    """The ids that show each fault, and those that clear each suspicion: every record and log line that truly does."""
    for order in orders:
        s.mark(order["no"], *sorted(order["shows"]))
    for note in notices:
        wrong = ["ahead"] if note["key"] not in note["order"]["got"] else []
        s.mark(note["id"], *wrong)
        s.log("recall-notices", "rn-1", note["ms"], "INFO", "find",
              "notice made notice=%s order=%s supplier=%s number=%s hall=%s placed=%s" % (
                  note["id"], note["order"]["no"], RECALLS[note["key"]][0], RECALLS[note["key"]][1], note["hall"],
                  s.stamp(note["order"]["placed"])), *wrong)
        if note["sent"] is not None:
            ms = s.at(note["sent"], "12:00") + 40 * int(note["id"][3:]) % 90000
            after = note["sent"] >= MAIL_DAY
            through = ["mail-works"] if after else []
            s.mark(note["id"], *through)
            s.log("recall-notices", "rn-1", ms, "INFO", "send", "notice delivered notice=%s order=%s kind=recall%s" % (
                note["id"], note["order"]["no"], " via=mailhub" if after else ""), *(through + wrong))
    for row in refunds:
        found = []
        if row["article"] in row["order"]["door"] and row["key"] in row["order"]["got"]:
            found.append("part")
        if row["key"] not in row["order"]["got"]:
            found.append("ahead")
        s.mark(row["id"], *found)
        s.log("recall-refunds", "rr-1", row["ms"], "INFO", "run", "refund made refund=%s order=%s supplier=%s number=%s cents=%d" % (
            row["id"], row["order"]["no"], RECALLS[row["key"]][0], RECALLS[row["key"]][1], row["cents"]), *found)
    for move in w.lorries:
        if move["key"]:
            s.mark(move["id"], "moved")
            s.mark(move["lot"], "moved")
    for rec in w.lots.values():
        if rec["follow"]:
            s.mark(rec["follow"][0], "amend")
            s.mark(rec["number"], "amend")
    for ident, _, _, _, lot, _ in w.deliveries:
        if any(rec["follow"] and rec["follow"][0] == lot for rec in w.lots.values()):
            s.mark(ident, "amend")
    for row in counts:
        if row["unit"] == "case":
            s.mark(row["id"], "cases")
    for entry in booked:
        row = entry["count"]
        found = ["cases"] if row["unit"] == "case" else []
        if entry["day"] > PRICE_DAY:
            found.append("price-works")  # at the new cost, and right about it
        elif row["unit"] == "case":
            found.append("before-price")
        s.mark(entry["id"], *found)
        s.log("recall-writeoffs", "rw-1", entry["ms"], "INFO", "book",
              "write off booked entry=%s count=%s hall=%s article=%s packs=%d cents=%d price=%d" % (
                  entry["id"], row["id"], row["hall"], entry["article"], entry["packs"], entry["cents"], entry["price"]), *found)


def since_of(s, orders, w, notices, refunds, booked):
    """The first day (UTC) with a spoiled record, for each fault: a wrong one, or the night that should have written one."""
    found = {name: [] for name in ("ahead", "moved", "amend", "part", "cases")}
    warned = {(n["order"]["no"], n["key"]) for n in notices}
    found["ahead"] += [n["day"] for n in notices if n["key"] not in n["order"]["got"]]
    unwarned = []  # the days of the recalls that somebody was not warned about
    for order in orders:
        for key in order["got"]:
            if (order["no"], key) not in warned and order["how"][key] == {"delivery"}:
                unwarned += [night_of(s, p["since"]) - 1 for p in w.lots[key]["places"] if p["hall"] == order["hall"]]
    found["ahead"] += unwarned
    for rec in w.lots.values():
        if rec["follow"]:
            found["amend"].append(night_of(s, rec["follow"][1]))
    for move in w.lorries:
        if move["key"]:
            found["moved"].append(max(w.lots[move["key"]]["held"], night_of(s, move["at"])))
    found["part"] += [r["day"] for r in refunds if r["article"] in r["order"]["door"] and r["key"] in r["order"]["got"]]
    found["cases"] += [e["day"] for e in booked if e["count"]["unit"] == "case"]
    days = {name: [min(some)] for name, some in found.items()}
    # a record that is missing: the night that should have written it, or the day of what it is about. For a follow-up
    # that is the day the message came; for a lorry that left after the recall was known, the day it left.
    days["amend"].append(days["amend"][0] - 1)
    if unwarned and min(unwarned) == days["ahead"][0]:  # for a notice never made: the night after the recall
        days["ahead"].append(days["ahead"][0] + 1)
    if any(move["key"] and w.lots[move["key"]]["held"] < night_of(s, move["at"]) == days["moved"][0] for move in w.lorries):
        days["moved"].append(days["moved"][0] - 1)
    return {name: tuple(s.day(day) for day in some) for name, some in days.items()}


def sheets(s, w):
    """What only the log lines say, as a list a repair can read."""
    follow = sorted((rec["supplier"], rec["number"], rec["article"], rec["follow"][0]) for rec in w.lots.values() if rec["follow"])
    s.sheet("follow_ups", "".join("%s,%s,%s,%s\n" % row for row in [("supplier", "number", "article", "lot")] + follow))
    moved = sorted((m["id"], m["lot"]) for m in w.lorries)
    s.sheet("moved", "".join("%s,%s\n" % row for row in [("transfer", "lot")] + moved))


def complaints(s, orders, w, notices, refunds, by_hand, counts):
    """The numbered list of HB-2510: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    warned = {(n["order"]["no"], n["key"]): n for n in notices}
    money = {(x["order"]["no"], x["key"]): x for x in refunds}
    pool = s.stream("complaints").sample(orders, len(orders))
    pool = sorted(pool, key=lambda o: (int(o["no"][2:]) * 7919) % 10007)

    def pick(test):
        for order in pool:
            if order["no"] not in used:
                key = next((k for k in sorted(RECALLS) if test(order, k)), None)
                if key:
                    used.add(order["no"])
                    return order, key
        raise ValueError("no order for a report")

    name = lambda key: ARTICLES[w_article(key)][0]
    when = lambda o, key: s.day((next(ms for a, _, ms in o["picks"] if a == w_article(key)) - s.at(0)) // (24 * HOUR))
    only = lambda o, k: set(o["got"]) <= {k} and not any((o["no"], x) in warned for x in RECALLS if x != k) and not any(
        (o["no"], x) in by_hand for x in RECALLS)
    clean = lambda o, k: only(o, k) and w_article(k) not in o["door"]
    missed = lambda o, k, how: k in o["got"] and o["how"][k] == {how} and (o["no"], k) not in warned and clean(o, k) and o["sure"][k]
    ahead = lambda o, k: k in o["got"] and o["how"][k] == {"delivery"} and (o["no"], k) not in warned and clean(o, k)
    right = lambda o, k: k in o["got"] and (o["no"], k) in warned and clean(o, k)
    lines = []

    def say(found, text, behind):
        order, key = found
        lines.append((text % {"order": order["no"], "shop": order["shop"], "what": name(key),
                              "day": when(order, key) if any(a == w_article(key) for a, _, _ in order["picks"])
                              else s.day(order["deliver"])}, behind))

    say(pick(lambda o, k: k == "soup" and ahead(o, k)),
        "Order %(order)s had %(what)s on %(day)s, the neighbour got our letter and she did not.", "ahead")
    say(pick(lambda o, k: (o["no"], k) in money and money[o["no"], k]["sent"] is not None and w_article(k) in o["door"]
             and only(o, k) and k in o["got"]),
        "Shop in %(shop)s: order %(order)s got all of the %(what)s back on the bank, and our driver had already given him part "
        "of it.", "part")
    say(pick(lambda o, k: k == "butter" and missed(o, k, "lorry")),
        "Order %(order)s has %(what)s from %(day)s, read about it in the paper, nothing from us.", "moved")
    say(pick(lambda o, k: k == "soup" and k not in o["got"] and (o["no"], k) not in warned and only(o, k) and o["hall"] == "in-1"
             and any(a == "A-101" and ms < s.at(-11, "00:00") for a, _, ms in o["picks"])
             and all(a != "A-101" or ms < s.at(-11) for a, _, ms in o["picks"])),
        "Order %(order)s had %(what)s on %(day)s and heard nothing. Is it safe to eat?", None)
    say(pick(lambda o, k: k == "yoghurt" and missed(o, k, "follow")),
        "Order %(order)s: the lot on the %(what)s is on the list at the door of the shop, we never told him. From %(day)s.",
        "amend")
    say(pick(lambda o, k: k == "soup" and (o["no"], k) in money and money[o["no"], k]["sent"] is not None and
             k not in o["got"] and (o["no"], k) in warned and clean(o, k) and o["picks"]),
        "Order %(order)s got a letter and money back for %(what)s, but his only came on %(day)s, after it was all gone.", "ahead")
    n4 = pick(lambda o, k: (o["no"], k) in by_hand and (o["no"], k) in warned and k == "soup" and not o["shows"]
              and set(o["got"]) <= {"soup"})
    say(n4, "Order %(order)s was paid out for the %(what)s at the counter of the shop, and asks why nothing shows at his bank.",
        None)

    def counted(hall, article):
        return next(c for c in counts if c["hall"] == hall and w.lots[c["key"]]["article"] == article)

    soup = counted("in-2", "A-101")
    lines.append(("Tilburg hall: we took %d cases of tomato soup off the shelf on %s, finance has %d packs written off."
                  % (soup["qty"], s.day(soup["day"]), soup["qty"]), "cases"))
    say(pick(lambda o, k: k == "spinach" and missed(o, k, "lorry")),
        "Order %(order)s, %(what)s delivered on %(day)s, the lady says her sister was told and she was not.", "moved")
    say(pick(lambda o, k: k == "sauce" and (o["no"], k) in warned and k not in o["got"] and only(o, k) and not o["picks"]
             and o["deliver"] > 0),
        "Order %(order)s has a letter about %(what)s, and the box only comes on %(day)s.", "ahead")
    say(pick(lambda o, k: k == "soup" and right(o, k) and (o["no"], k) in money and money[o["no"], k]["sent"] is not None
             and next(l for l in o["lines"] if l["article"] == "A-101")["offer"]),
        "Order %(order)s: the shelf says more for %(what)s than the bank got him back.", None)
    say(pick(lambda o, k: k == "salmon" and missed(o, k, "follow")),
        "Order %(order)s ate %(what)s from %(day)s. The supplier's own page names the lot. We were silent.", "amend")
    spinach = next(c for c in counts if c["hall"] == "in-1" and c["key"] == "spinach")
    lines.append(("Utrecht hall: %d of frozen spinach off the shelf on %s and finance has %d. Should that not be cases?"
                  % (spinach["qty"], s.day(spinach["day"]), spinach["qty"]), None))
    say(pick(lambda o, k: k == "butter" and missed(o, k, "lorry")),
        "Shop in %(shop)s: two people ask about %(what)s from %(day)s. One is order %(order)s, he had no letter.", "moved")
    say(pick(lambda o, k: k == "sauce" and right(o, k) and (o["no"], k) in money and money[o["no"], k]["sent"] is None),
        "Order %(order)s had the letter this morning about %(what)s, and there is no money on his account yet.", None)
    say(pick(lambda o, k: (o["no"], k) in money and money[o["no"], k]["sent"] is None and k in o["got"] and w_article(k)
             in o["door"] and only(o, k)),
        "Order %(order)s says a pack of %(what)s was paid back at the door on %(day)s already. What happens to the rest?",
        "part")
    say(pick(lambda o, k: k == "bars" and right(o, k)),
        "Order %(order)s got a letter about %(what)s, the lot printed on his box is another one. Why did we write?", None)
    hummus = counted("in-2", "A-155")
    lines.append(("Tilburg hall again: %d cases of hummus on %s, and the sheet of finance says %d."
                  % (hummus["qty"], s.day(hummus["day"]), hummus["qty"]), "cases"))
    pulled = lambda o, k: min((p["since"] for p in w.lots[k]["places"] if p["hall"] == o["hall"] and p["since"]), default=s.end)
    late = lambda o, k: any(a == w_article(k) for a, _, _ in o["picks"]) and all(
        ms >= pulled(o, k) for a, _, ms in o["picks"] if a == w_article(k))
    say(pick(lambda o, k: (o["no"], k) in warned and k not in o["got"] and only(o, k) and late(o, k)),
        "Order %(order)s had a letter about %(what)s, his was packed on %(day)s, well after we pulled it.", "ahead")
    off = next(o for o in pool if o["no"] not in used and o["state"] == "cancelled" and any(
        l["article"] == "A-101" for l in o["lines"]) and s.at(-13) < o["placed"] < s.at(-7))
    used.add(off["no"])
    lines.append(("Order %s took the tomato soup and the rest off again, and asks why he had no letter like his brother."
                  % off["no"], None))
    return lines


def nothing_behind(lines, orders, booked):
    """Refuses a world where a report that the key calls "none" has a fault behind it, on any line of the order."""
    by_number = {order["no"]: order for order in orders}
    for text, behind in lines:
        if behind is not None:
            continue
        numbers = re.findall(r"TP\d+", text)
        for number in numbers:
            if by_number[number]["shows"]:
                raise ValueError("report without a fault, but %s shows %s" % (number, sorted(by_number[number]["shows"])))
        if not numbers:  # the count of the first hall
            said = int(re.search(r": (\d+) of frozen spinach", text).group(1))
            if not any(e["count"]["hall"] == "in-1" and e["count"]["unit"] == "pack" and e["packs"] == e["count"]["qty"] == said
                       for e in booked):
                raise ValueError("report without a fault, but no such entry is right")


def tracker(s, lines, by_hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2510, "bug", "open", s.at(-3, "09:10"), "Calls about goods that were called back",
             "Customers, shops, halls, all about the recalls of the last two weeks. I add them here as they come.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "09:45"),
               "It is the mail. Since Monday the letters go through the new mail service (recall-notices 1.2.0), and half of them "
               "never arrive."),
              ("Sanne de Wit", s.at(-2, "11:05"),
               "Finance is sure the write-offs are off since the new cost prices of Tuesday (recall-writeoffs 1.1.0)."),
              ("Sanne de Wit", s.at(-1, "16:30"), "Twenty now. I don't think it is one thing, and some may be nothing at all. "
               "Everybody here needs an answer, so for each line what it was, please.")], links=(2518, 2519))
    s.ticket(2511, "task", "done", s.on("2026-02-06T10:00"), "Some customers get the same warning twice",
             "An order that is picked in two goes is in the picks two times, and gets two letters.",
             [("Mirela Dobre", s.on("2026-02-09T16:30"), "Done. An order is picked the day it comes in, so the order list says "
               "the same as the picks, with one row each.")])
    s.ticket(2512, "task", "done", s.at(-20, "11:15"), "Customers can order a week ahead",
             "You choose the day. We start when the app is out.",
             [("Mirela Dobre", s.at(-13, "05:40"), "Live. From today an order can be for up to a week ahead, and is picked on the "
               "morning of that day.")])
    s.ticket(2513, "task", "done", s.at(-18, "09:00"), "Utrecht and Tilburg help each other out",
             "When one hall runs short the other sends what it has, by lorry, instead of us selling nothing.",
             [("Noor Haddou", s.at(-9, "06:10"), "Started. Scanners at both loading bays.")])
    s.ticket(2514, "task", "done", s.at(-19, "14:00"), "Suppliers can tell us about more lots",
             "When a supplier finds more bad lots later, he no longer has to phone. His new system sends a second message "
             "under the same number, with all lots named.",
             [("Mirela Dobre", s.at(-8, "08:20"), "All five suppliers are on the new system.")])
    s.ticket(2515, "task", "done", s.at(-15, "13:30"), "Drivers give money back for what is not in the box",
             "No more waiting for support when a pack is short or broken.",
             [("Sander Kuipers", s.at(-7, "07:00"), "On. The app of the driver books it on the order, at the door.")])
    s.ticket(2516, "task", "done", s.at(-10, "10:30"), "Tilburg takes its own stock off the shelves",
             "They no longer wait for somebody from Utrecht.",
             [("Noor Haddou", s.at(-6, "07:15"), "Tilburg has the handhelds of the old warehouse for now. They scan whole cases, "
               "which saves them a lot of time.")])
    s.ticket(2517, "task", "open", s.at(-5, "15:40"), "Send the suppliers their bills on Monday",
             "The first claim goes out this Monday. The rest follow on %s, with cases from Tilburg in them." % s.day(3),
             [("Sander Kuipers", s.at(-4, "09:05"), "The first went out. Nothing to do on our side, the job runs by itself.")])
    s.ticket(2518, "task", "open", s.at(-4, "12:00"), "Figures for the food authority",
             "On %s I take who was warned, what was paid back and what was written off out of the stores, as they stand then. "
             "A customer we missed, or one we wrote to for nothing, ends up in the report that way." % s.day(4))
    missed = sum(1 for (_, key), _ in by_hand.items() if key != "soup")
    s.ticket(2519, "task", "done", s.at(-7, "18:30"), "Money from the till for people who phoned",
             "Shops may pay back at the counter what somebody paid for goods we called back.",
             [("Sanne de Wit", s.at(-1, "17:00"), "%d were paid at the till, all in `by_hand` of the refunds (%d of them had no "
               "letter). They must not get it a second time." % (len(by_hand), missed))])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("recall-intake", CO, "1.0.0", "intake: the messages of the suppliers", "Mirela Dobre", -60, -58)
    out("recall-holds", CO, "1.0.0", "holds: take a lot off the shelves", "Mirela Dobre", -58, -56)
    out("recall-notices", CO, "1.0.0", "notices: warn who may have it", "Mirela Dobre", -56, -54)
    out("recall-refunds", SW, "1.0.0", "refunds: money back for what was called back", "Sander Kuipers", -54, -52)
    out("recall-writeoffs", LS, "1.0.0", HANDHELDS, "Noor Haddou", -36, -35)
    out("recall-claims", SW, "1.0.0", CLAIM_PACKS, "Sander Kuipers", -35, -34)
    out("recall-doorstep", LS, "1.0.0", "doorstep: book what drivers take back", "Noor Haddou", -41, -40)
    out("recall-notices", CO, "1.1.0", GOES, "Mirela Dobre", -39, -38)
    out("recall-intake", CO, "1.1.0", TWICE, "Mirela Dobre", -31, -30)
    out("recall-refunds", SW, "1.1.0", RECEIPT, "Sander Kuipers", -28, -27)
    out("recall-holds", CO, "1.1.0", PASSED, "Mirela Dobre", -24, -23)
    out("recall-notices", CO, "1.2.0", MAIL, "Mirela Dobre", -12, MAIL_DAY, "release-mail")
    out("recall-writeoffs", LS, "1.1.0", PRICE, "Noor Haddou", -11, PRICE_DAY, "release-price")
    for job, key, value, day, who, why in (
            ("recall-notices", "order_ahead_days", 6, AHEAD_DAY, "Mirela Dobre", "HB-2512"),
            ("recall-holds", "halls_pass_stock", True, MOVE_DAY, "Noor Haddou", "HB-2513"),
            ("recall-intake", "follow_ups", True, FOLLOW_DAY, "Mirela Dobre", "HB-2514"),
            ("recall-refunds", "money_at_the_door", True, DOOR_DAY, "Sander Kuipers", "HB-2515"),
            ("recall-writeoffs", "own_counts_in_the_south", True, CASE_DAY, "Noor Haddou", "HB-2516"),
            ("recall-notices", "mail", "mailhub", MAIL_DAY, "Mirela Dobre", "the old mail server goes")):
        for env, before in (("staging", 2), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "05:30"), key, value, who, why)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "ahead": {
        **dict.fromkeys((-18, -14, -13), "money, a recall or an order from before the first wrong notice, rightly recorded"),
        **dict.fromkeys((-10, -9), "a delivery from before the recall was known, right as it went"),
        -3: "a refund sent after the first wrong record",
    },
    "amend": {
        **dict.fromkeys((-13, -11, -7, -6), "the order, its delivery and the first message of the recall, all rightly recorded"),
        -2: "a refund by hand after the first wrong record",
    },
    "cases": {
        **dict.fromkeys((-18, -16, -13), "money and holds from before the first wrong write-off, rightly recorded"),
        -6: "the count as the hall entered it, which is right; the night after booked it wrong",
    },
    "moved": {
        -13: "the order was placed, rightly, before the recall",
        -8: "the lorry left before the recall was known",
        -2: "a refund by hand after the first wrong record",
    },
    "part": {
        -18: "money from before the fault, rightly recorded",
        -7: "the recall came in and the order went out, both rightly recorded; the run after paid wrong",
        -3: "a refund sent after the first wrong one was written",
    },
}
