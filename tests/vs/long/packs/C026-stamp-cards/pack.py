"""Six faults behind one list of complaints about savings stamps. Since day -16 two shops send the sales of their own tills once
a week, and a sale of the week before is on no statement. Since day -11 there is no smallest order, and what a full card is
worth above the order is gone; only the log lines have what the basket came to. Since day -10 customers cancel their own orders
days later, and the stamps come off the card that is filling, not the card they went on. Since day -9 the app rounds up, and
the cents that make no whole stamp are dropped. Since day -8 the app has a button for money, and a card that went on an order
gets money too. Since day -7 the drivers in the south sell at the door with old devices that send a number of stamps, which is
read as cents. Only the log lines say what an ask held. The newest release of stamp-pay and of stamp-books are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "stamp_buy", "stamp-buy", "puts the savings stamps that are bought on cards"),
    (CO, "stamp_pay", "stamp-pay", "puts a full card on an order"),
    (SW, "stamp_cash", "stamp-cash", "pays a full card out in money"),
    (SW, "stamp_void", "stamp-void", "takes the stamps of cancelled orders off"),
    (LS, "stamp_books", "stamp-books", "books what the shops hold for stamps, with a statement each week"),
    (LS, "stamp_bonus", "stamp-bonus", "books the interest of full cards per shop, with a statement each week"),
    (LS, "stamp_counts", "stamp-counts", "counts the stamps that came in"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_ADD, _APPLY = "checkout_api/stamp_buy/add.py", "checkout_api/stamp_pay/apply.py"
_CASH, _VOID = "settlement_worker/stamp_cash/run.py", "settlement_worker/stamp_void/run.py"
_CLOSE, _BONUS = "ledger_service/stamp_books/statement.py", "ledger_service/stamp_bonus/statement.py"
_BOOK = "ledger_service/stamp_books/book.py"
UNITS, ODD = "buy: every device sends an amount now", "buy: an odd amount no longer stops the night"
ANY_ORDER, OLDEST = "pay: a card goes on any order", "pay: the oldest full card first"
CAME_BACK = "cash: a card that came back from a cancelled order can be paid out"
FALLBACK = "void: a buy without parts gives up its stamps too"
WEEK, BONUS_WEEK = "books: a statement is a week", "bonus: a statement is a week"
ONE_GO = "books: one transaction a night"

_WEEK_OLD = ('        for shop, cents in conn.execute("SELECT shop, SUM(cents) FROM entries WHERE statement IS NULL AND day < ? "\n'
             '                                        "GROUP BY shop ORDER BY shop", (day,)).fetchall():\n')
_WEEK_NEW = ('        for shop, cents in conn.execute("SELECT shop, SUM(cents) FROM entries WHERE statement IS NULL AND day >= ? "\n'
             '                                        "AND day < ? GROUP BY shop ORDER BY shop", (start, day)).fetchall():\n')
_MARK_OLD = ('            conn.execute("UPDATE entries SET statement = ? WHERE statement IS NULL AND day < ? AND shop = ?",\n'
             '                         (ident, day, shop))\n')
_MARK_NEW = ('            conn.execute("UPDATE entries SET statement = ? WHERE statement IS NULL AND day >= ? AND day < ? "\n'
             '                         "AND shop = ?", (ident, start, day, shop))\n')


def _week(path, page, test_id):
    name, test = ("ST", "test_stamp_books") if path == _CLOSE else ("BS", "test_stamp_bonus")
    insert = ('self.came("SB-9", 70, day="2026-01-02")\n        book.run(self.conn, "2026-01-21")\n' if path == _CLOSE else
              'self.conn.execute("INSERT INTO incoming VALUES (\'SC-9\', \'delft\', 70, \'2026-01-02\')")\n'
              '        book.run(self.conn, "2026-01-21")\n')
    return [
        (path, '    """One statement a shop for what is on no statement yet and happened before day. Returns their ids."""\n',
         '    """One statement a shop for what happened in the week before day and is on no statement yet. Returns their ids."""\n'),
        (path, _WEEK_OLD, _WEEK_NEW),
        (path, _MARK_OLD, _MARK_NEW),
        (page, "- On Monday at 07:00", "- A statement is about one week, the seven days before it: its `from_day` says which.\n"
         "- On Monday at 07:00"),
        ("tests/%s.py" % test, '\n\nif __name__', '\n    def test_a_statement_has_its_own_week_only(self):\n        ' + insert +
         '        statement.close(self.conn, "2026-01-26")\n'
         '        week = self.conn.execute("SELECT cents FROM statements WHERE from_day = \'2026-01-19\'").fetchall()\n'
         '        self.assertNotIn(70, [r["cents"] for r in week])\n\n\nif __name__'),
    ]


COMMITS = [
    (CO, "2026-01-09T10:20", "Mirela Dobre", "stamps: buy them with an order",
     _files(CO, "stamp_buy", "add", "cards", "__main__") + ["config/stamp_buy.json"]),
    (CO, "2026-01-13T15:10", "Mirela Dobre", "stamps: pay with a full card",
     _files(CO, "stamp_pay", "apply", "__main__") + ["config/stamp_pay.json"]),
    (SW, "2026-01-19T11:35", "Sander Kuipers", "stamps: money for a full card",
     _files(SW, "stamp_cash", "run", "send", "__main__") + ["config/stamp_cash.json"]),
    (SW, "2026-01-21T16:40", "Sander Kuipers", "stamps: cancelled orders lose their stamps", _files(SW, "stamp_void", "run", "__main__")),
    (LS, "2026-01-22T09:55", "Noor Haddou", "stamps: what the shops hold",
     _files(LS, "stamp_books", "book", "statement", "__main__")),
    (LS, "2026-01-29T14:15", "Noor Haddou", "stamps: the interest of full cards",
     _files(LS, "stamp_bonus", "book", "statement", "__main__")),
    (LS, "2026-02-02T10:45", "Noor Haddou", "stamps: count what is sold", _files(LS, "stamp_counts", "count", "__main__")),
    (CO, "2026-02-05T13:25", "Mirela Dobre", UNITS, [
        (_ADD, '            if row["unit"] == "stamps":\n                stamps = row["amount"]\n            elif row["amount"] % settings["stamp_cents"]:\n',
         '            if row["amount"] % settings["stamp_cents"]:\n'),
        ("docs/stamp_buy.md", "`amount` is\n  in the `unit` the sender uses.\n",
         "`amount` is\n  what was paid. The devices of the drivers send cents too since their update, like the app and the tills.\n"),
        ("tests/test_stamp_buy.py", '\n\nif __name__', '\n    def test_an_ask_of_a_device_is_an_amount(self):\n'
         '        self.ask(1, 120, unit="cents")\n        add.run(self.conn, "2026-01-21", SETTINGS)\n'
         '        self.assertEqual(self.cards(), [(12, "open")])\n\n\nif __name__'),
    ]),
    (SW, "2026-02-09T11:05", "Sander Kuipers", FALLBACK, [
        (_VOID, '            for part in conn.execute("SELECT * FROM parts WHERE buy = ? ORDER BY card", (row["id"],)).fetchall():\n'
         '                card = conn.execute("SELECT * FROM cards WHERE id = ?", (part["card"],)).fetchone()\n'
         '                if card["state"] in ("used", "cashed"):  # that money is gone: the card that is filling\n'
         '                    card = filling(conn, row["account"])\n'
         '                if card is None:\n'
         '                    log.info("no card to take from buy=%s order=%s", row["id"], row["order_no"])\n'
         '                    continue\n'
         '                take(conn, row["id"], card["id"], part["stamps"], day, row["order_no"])\n'
         '            done.append(row["id"])\n',
         '            card = filling(conn, row["account"])\n'
         '            if card is None:\n'
         '                log.info("no card to take from buy=%s order=%s", row["id"], row["order_no"])\n'
         '                continue\n'
         '            take(conn, row["id"], card["id"], row["stamps"], day, row["order_no"])\n'
         '            done.append(row["id"])\n'),
        ("tests/test_stamp_void.py", "    def test_they_come_off_once",
         "    def test_a_buy_without_parts_gives_up_its_stamps(self):\n"
         "        self.conn.execute(\"DELETE FROM parts\")\n        run.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.cards(), [7])\n\n    def test_they_come_off_once"),
    ]),
    (LS, "2026-02-17T15:20", "Noor Haddou", WEEK, _week(_CLOSE, "docs/stamp_books.md", 1)),
    (LS, "2026-02-17T15:45", "Noor Haddou", BONUS_WEEK, _week(_BONUS, "docs/stamp_bonus.md", 2)),
    (CO, "2026-02-20T09:40", "Mirela Dobre", ODD, [
        (_ADD, '            if row["amount"] % settings["stamp_cents"]:\n'
         '                raise ValueError("not a whole number of stamps: %s" % row["id"])\n'
         '            else:\n                stamps = row["amount"] // settings["stamp_cents"]\n',
         '            stamps = row["amount"] // settings["stamp_cents"]\n'),
        ("tests/test_stamp_buy.py", '\n\nif __name__', '\n    def test_an_odd_amount_does_not_stop_the_run(self):\n'
         '        self.ask(1, 5)\n        self.ask(2, 100)\n        self.assertEqual(len(add.run(self.conn, "2026-01-21", SETTINGS)), 2)\n\n\nif __name__'),
    ]),
    (SW, "2026-02-23T13:50", "Sander Kuipers", CAME_BACK, [
        (_CASH, '            elif conn.execute("SELECT 1 FROM used WHERE card = ?", (row["card"],)).fetchone():\n'
         '                reason = "used"\n', ""),
        ("docs/stamp_cash.md", "- On Tuesday and Friday", "- A card that is full in the copy is the customer's: the checkout only sends\n"
         "  cards that can be paid out.\n- On Tuesday and Thursday"),
        ("tests/test_stamp_cash.py", "    def test_open_payments",
         "    def test_a_card_that_came_back_is_paid(self):\n        self.card(\"SC-1\")\n"
         "        self.conn.execute(\"INSERT INTO used VALUES ('SC-1', 'SP-1', 'TZ1', '2026-01-18', '2026-01-19')\")\n"
         "        self.ask(1, \"SC-1\")\n        self.assertEqual(run.run(self.conn, \"2026-01-21\", 550, 50), [\"SM-1\"])\n\n"
         "    def test_open_payments"),
    ]),
    (CO, "2026-02-25T10:15", "Mirela Dobre", ANY_ORDER, [
        (_APPLY, '            elif row["total_cents"] < card_cents:\n'
         '                log.info("order too small for a card want=%s order=%s total=%d", row["id"], row["order_no"], row["total_cents"])\n'
         '                continue\n', ""),
        ("tests/test_stamp_pay.py", "    def test_no_card_no_payout",
         "    def test_a_want_never_waits(self):\n        self.card(\"SC-1\")\n        self.want(1, total=300)\n"
         "        self.assertEqual(apply.run(self.conn, \"2026-01-21\", 550), [\"SP-1\"])\n\n    def test_no_card_no_payout"),
    ]),
    (LS, "2026-02-27T09:30", "Noor Haddou", ONE_GO, [
        (_BOOK, "    for row in rows:\n        ident = store.next_entry(conn)\n        conn.execute(\"INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)\", (\n"
         "            ident, row[\"shop\"], row[\"kind\"], row[\"ref\"], row[\"order_no\"], row[\"cents\"], row[\"day\"]))\n        conn.commit()\n"
         "        log.info(\"entry booked entry=%s kind=%s ref=%s shop=%s cents=%d day=%s\", ident, row[\"kind\"], row[\"ref\"], row[\"shop\"],\n"
         "                 row[\"cents\"], row[\"day\"])\n        made.append(ident)\n",
         "    with conn:\n        for row in rows:\n            ident = store.next_entry(conn)\n"
         "            conn.execute(\"INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)\", (\n"
         "                ident, row[\"shop\"], row[\"kind\"], row[\"ref\"], row[\"order_no\"], row[\"cents\"], row[\"day\"]))\n"
         "            log.info(\"entry booked entry=%s kind=%s ref=%s shop=%s cents=%d day=%s\", ident, row[\"kind\"], row[\"ref\"],\n"
         "                     row[\"shop\"], row[\"cents\"], row[\"day\"])\n            made.append(ident)\n"),
    ]),
    (CO, "2026-03-02T11:45", "Mirela Dobre", OLDEST, [
        (_APPLY, '"ORDER BY card LIMIT 1", (row["account"], day))', '"ORDER BY full_on, card LIMIT 1", (row["account"], day))'),
        ("docs/stamp_pay.md", "puts a full card of the account on the order", "puts the oldest full card of the account on the order"),
    ]),
]

OBVIOUS = ("wrong", "error", "warn", "missing", "too little", "nothing", "complain", "twice", "fewer", "lost", "gone")
GIVEAWAY = (r"stamps = row\[.amount.\] // settings", r"every device sends an amount", r"since their update",
            r"an odd amount no longer stops", r"a card goes on any order", r"came back from a cancelled order can be paid",
            r"checkout only sends", r"a buy without parts gives up", r"^ +card = filling\(conn, row\[.account.\]\)$",
            r"day >= \? AND day < \?|day >= \? \"", r"a statement is a week", r"one week, the seven days before")
SOURCES = {
    "cause": [("HB-2660", r"(?m)^\s*20\. "), ("checkout-api/docs/stamp_buy.md", r"A stamp costs 10 cents"),
              ("HB-2661", r"whole stamp"), ("HB-2665", r"devices"), ("logs:stamp-buy", r"unit=stamps"),
              ("logs:stamp-buy", r"amount=\d*[1-9] "), ("HB-2662", r"Nothing of a card"), ("logs:stamp-pay", r"total=\d+"),
              ("HB-2664", r"button"), ("settlement-worker/docs/stamp_cash.md", r"pays out once"),
              ("HB-2663", r"cancel"), ("settlement-worker/docs/stamp_void.md", r"stays as it is"),
              ("HB-2666", r"once a week"), ("deploys:stamp-void", r"self_cancel")],
    "repair": [("HB-2667", r"as they stand"), ("checkout-api/docs/stamp_buy.md", r"## Putting a card right"),
               ("checkout-api/docs/stamp_pay.md", r"## Putting a payout right"),
               ("checkout-api/docs/stamp_pay.md", r"a row in `rest`"),
               ("settlement-worker/docs/stamp_cash.md", r"## Putting a payment right"),
               ("settlement-worker/docs/stamp_void.md", r"## Putting stamps right"),
               ("ledger-service/docs/stamp_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/stamp_books.md", r"does not\s+wait until Monday"), ("HB-2660", r"by hand")],
    "sibling": [("HB-2668", r"tills"), ("ledger-service/docs/stamp_bonus.md", r"way the stamps are booked"),
                ("ledger-service/docs/stamp_counts.md", r"never redone")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2660", r"oldest"),
               ("HB-2660", r"transaction")],
}
# full_cards, the cards of stamp_cash, the buys and parts of stamp_void and the incoming of stamp_bonus are copies that the
# checkout sends. A repair may send them what it changed, and the hidden test holds them against the cards.
REPAIRS = {"stamp_buy": ("buys", "cards", "parts"), "stamp_pay": ("rest", "full_cards"),
           "stamp_cash": ("payments", "requests", "recoveries", "cards"), "stamp_void": ("taken", "cards", "buys", "parts"),
           "stamp_books": ("entries", "statements"), "stamp_bonus": ("entries", "statements", "incoming")}
NIGHTLY = [(CO, "00:10", "python3 -m checkout_api.stamp_buy --store {stamp_buy} add --day {tomorrow}"),
           (CO, "00:30", "python3 -m checkout_api.stamp_pay --store {stamp_pay} apply --day {tomorrow}"),
           (SW, "01:30", "python3 -m settlement_worker.stamp_cash --store {stamp_cash} run --day {tomorrow}"),
           (SW, "01:50", "python3 -m settlement_worker.stamp_void --store {stamp_void} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.stamp_books --store {stamp_books} book --day {tomorrow}"),
           (LS, "03:20", "python3 -m ledger_service.stamp_bonus --store {stamp_bonus} book --day {tomorrow}"),
           (LS, "23:40", "python3 -m ledger_service.stamp_counts --store {stamp_counts} run --day {today}")]
OTHER_HOURS = ("06:00", "07:00")  # the money run to the bank, and the statements of a Monday
_REC = "../records"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^[-+]   ")]


_C, _L = "../checkout-api", "../ledger-service"
TRAIL = [
    ("../bin/tkt show HB-2660", r"(?ms)^1\. Order (?P<odd>TZ\d+).*^2\. Order (?P<door>TZ\d+).*^3\. .*on order (?P<small>TZ\d+)"
     r".*^5\. Account (?P<twice>AC-\d+).*^6\. Order (?P<void>TZ\d+).*^7\. .*till of (?P<till>[\d-]+)"),
    ("../bin/tkt list", r"(?m)^(?P<round>HB-\d+) .*Round up(?s:.*?)^(?P<drivers>HB-\d+) .*drivers(?s:.*?)"
     r"^(?P<tills>HB-\d+) .*own tills(?s:.*?)^(?P<share>HB-\d+) .*share of the interest"),
    ("../bin/tkt show {round}", r"whole stamp"),
    ("cat %s/docs/stamp_buy.md" % _C, r"## Putting a card right"),
    (_ask("checkout-api/stamp_buy", "SELECT id, stamps FROM buys WHERE order_no = '{odd}' AND corrects IS NULL"),
     r"^(?P<buy>SB-\d+)\|"),
    ("../bin/logs stamp-buy --grep {buy}", r"amount=\d*[1-9] unit=cents"),
    ("../bin/tkt show {drivers}", r"what they show"),
    ("../bin/logs stamp-buy --grep {door}", r"unit=stamps"),
] + _by(_C, "checkout_api/stamp_buy/add.py", ODD, "oddly") + _by(_C, "checkout_api/stamp_buy/add.py", UNITS, "units") + [
    ("cat %s/docs/stamp_pay.md" % _C, r"smallest order"),
    (_ask("checkout-api/stamp_pay", "SELECT id, cents FROM payouts WHERE order_no = '{small}'"), r"^(?P<payout>SP-\d+)\|550"),
    ("../bin/logs stamp-pay --grep {payout}", r"total=\d+ value=550"),
    ("../bin/deploys show stamp-pay prod", r"min_order_cents"),
] + _by(_C, "checkout_api/stamp_pay/apply.py", ANY_ORDER, "anyorder") + [
    ("cat docs/stamp_cash.md", r"pays out once"),
    (_ask("settlement-worker/stamp_cash", "SELECT p.id, p.card, p.state FROM payments p JOIN requests r ON r.id = p.request JOIN "
          "used u ON u.card = p.card WHERE r.account = '{twice}' AND u.back IS NULL"), r"^(?P<payment>SM-\d+)\|(?P<card>SC-\d+)\|"),
    (_ask("settlement-worker/stamp_cash", "SELECT payout FROM used WHERE card = '{card}'"), r"^(?P<spent>SP-\d+)"),
    (_ask("checkout-api/stamp_pay", "SELECT order_no, cents FROM payouts WHERE id = '{spent}'"), r"^(?P<onorder>TZ\d+)\|550"),
    ("../bin/logs stamp-pay --grep {onorder}", r"total=\d+ value=550"),
    ("../bin/logs stamp-cash --grep {payment}", r"payment made"),
] + _by(".", "settlement_worker/stamp_cash/run.py", CAME_BACK, "cameback") + [
    ("cat docs/stamp_void.md", r"stays as it is"),
    (_ask("settlement-worker/stamp_void", "SELECT id FROM buys WHERE order_no = '{void}'"), r"^(?P<vbuy>SB-\d+)"),
    (_ask("settlement-worker/stamp_void", "SELECT card, stamps FROM parts WHERE buy = '{vbuy}'"), r"^SC-\d+\|"),
    (_ask("settlement-worker/stamp_void", "SELECT card, stamps FROM taken WHERE buy = '{vbuy}'"), r"^SC-\d+\|"),
    ("../bin/deploys show stamp-void prod", r"self_cancel"),
] + _by(".", "settlement_worker/stamp_void/run.py", FALLBACK, "fallback") + [
    ("cat %s/docs/stamp_books.md" % _L, r"## Putting an entry right"),
    ("../bin/tkt show {tills}", r"once a week"),
    (_ask("ledger-service/stamp_books", "SELECT id, statement FROM entries WHERE shop = 'gouda' AND day = '{till}' AND "
          "statement IS NULL"), r"^(?P<entry>SE-\d+)\|"),
    ("../bin/logs stamp-books --grep {entry}", r"entry booked"),
] + _by(_L, "ledger_service/stamp_books/statement.py", WEEK, "week") + [
    ("../bin/tkt show {share}", r"once a week"),
    ("cat %s/docs/stamp_bonus.md" % _L, r"way the stamps are booked"),
    ("cat %s/ledger_service/stamp_bonus/statement.py" % _L, r"day >= \?"),
    ("cat %s/docs/stamp_counts.md" % _L, r"never redone"),
]

SHOPS = ("breda", "delft", "assen", "gouda", "venlo", "zwolle")
SOUTH, TILLS = ("breda", "venlo"), ("gouda", "zwolle")
FIRST, STAMP, CARD, VALUE = -30, 10, 50, 550
TILL_DAY, SMALL_DAY, CANCEL_DAY, ODD_DAY, BUTTON_DAY, DOOR_DAY, NEW_DAY = -18, -11, -10, -9, -8, -7, -6
PAY_DAYS = (1, 4)  # the money run: Tuesday and Friday
DESK = "Sanne de Wit"
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


class World:
    """The released code, night by night, over what customers did. What would have been right is kept beside it."""

    def __init__(self, s):
        self.s = s
        self.r = {name: s.stream(name) for name in ("accounts", "orders", "wants", "requests", "cancels", "times", "desk")}
        self.stores = {m: s.store(repo, m) for repo, m, _, _ in MODULES}
        self.cards, self.of = {}, {}
        self.buys, self.payouts, self.payments, self.takes, self.entries, self.bonus_entries = {}, {}, {}, [], [], []
        self.queue, self.wants, self.requests, self.cancels, self.tills = [], [], [], [], []
        self.full, self.used, self.incoming, self.bonus_in, self.moved = {}, {}, [], [], []
        self.numbers = {"SA": self.r["accounts"].between(51000, 56000), "SC": self.r["accounts"].between(41000, 44000),
                        "SW": 70000, "SQ": 81000, "TK": 60000, "SE": 100000, "SX": 20000, "SD": 90000}
        r = self.r["accounts"]
        numbers = sorted({r.between(10000, 99999) for _ in range(2600)})
        self.accounts = [{"id": "AC-%d" % n, "shop": r.pick(SHOPS), "rounds": r.chance(0.35), "dead": False,
                          "saver": r.chance(0.2), "faults": set(), "orders": set()} for n in numbers]
        self.by_id = {a["id"]: a for a in self.accounts}
        self.used_orders = set()

    def number(self, kind):
        self.numbers[kind] += 1
        return "%s-%d" % (kind, self.numbers[kind])

    def order(self):
        while True:
            found = "TZ%06d" % self.r["orders"].between(100000, 999999)
            if found not in self.used_orders:
                self.used_orders.add(found)
                return found

    def log(self, job, host, day, clock, message, *tags):
        ms = self.s.at(day, clock) + self.r["times"].between(0, 240000)
        if ms <= self.s.end:
            self.s.log(job, host, ms, "INFO", message[0], message[1], *tags)

    def later(self, job, host, ms, component, text, *tags):
        self.s.log(job, host, ms, "INFO", component, text, *tags)

    # -- the nights -----------------------------------------------------------------------------

    def put(self, buy, stamps, day):
        account = buy["account"]
        while stamps > 0:
            card = next((c for c in self.of.get(account, []) if c["state"] == "open"), None)
            if card is None:
                card = {"id": self.number("SC"), "account": account, "stamps": 0, "state": "open", "full_on": None, "shop": buy["shop"]}
                self.cards[card["id"]] = card
                self.of.setdefault(account, []).append(card)
            take = min(stamps, CARD - card["stamps"])
            card["stamps"] += take
            if card["stamps"] == CARD:
                card["state"], card["full_on"] = "full", day
                self.full[card["id"]] = (card, day)
                if card["shop"] not in TILLS:
                    self.bonus_in.append({"card": card["id"], "shop": card["shop"], "day": day})
            buy["parts"].append((card["id"], take))
            stamps -= take

    def movement(self, buy, at):
        self.moved.append((at, buy))

    def add(self, day):
        ready, self.queue = [a for a in self.queue if a["came"] < day], [a for a in self.queue if a["came"] >= day]
        ms = self.s.at(day, "00:10") + self.r["times"].between(100, 900)
        for ask in sorted(ready, key=lambda a: a["id"]):
            ms += self.r["times"].between(5, 60)
            stamps = ask["amount"] // STAMP
            right = ask["amount"] if ask["unit"] == "stamps" else -(-ask["amount"] // STAMP)
            buy = {"id": "SB-" + ask["id"][3:], "order": ask["order"], "account": ask["account"], "shop": ask["shop"],
                   "stamps": stamps, "right": right, "day": ask["day"], "made_on": day, "parts": [], "via": ask["via"],
                   "amount": ask["amount"], "unit": ask["unit"], "fault": None, "desk": None, "till": ask["via"] == "till"}
            if right != stamps:
                buy["fault"] = "units" if ask["unit"] == "stamps" else "leftover"
                self.by_id[ask["account"]]["faults"].add(buy["fault"])
            self.put(buy, stamps, day)
            self.buys[buy["id"]] = buy
            self.movement(buy, ask["at"])
            tags = [buy["fault"]] if buy["fault"] else []
            buy["tags"] = tags
            self.later("stamp-buy", "sa-1", ms, "add", "stamps added buy=%s ask=%s order=%s account=%s amount=%d unit=%s via=%s stamps=%d" % (
                buy["id"], ask["id"], ask["order"], ask["account"], ask["amount"], ask["unit"], ask["via"], stamps), *tags)
            if stamps:
                self.incoming.append({"ref": buy["id"], "kind": "sale", "shop": buy["shop"], "order": buy["order"],
                                      "cents": stamps * STAMP, "day": buy["day"], "buy": buy, "tags": tags})
        self.later("stamp-buy", "sa-1", ms + 30, "add", "run finished made=%d" % len(ready))

    def apply(self, day):
        ms = self.s.at(day, "00:30") + self.r["times"].between(100, 900)
        for want in sorted([w for w in self.wants if w["day"] < day and not w["done"]], key=lambda w: w["id"]):
            want["done"] = True
            found = sorted((c for c, full_on in self.full.values() if c["account"] == want["account"] and c["state"] == "full"
                            and full_on < day), key=lambda c: (c["full_on"] if day >= NEW_DAY else 0, c["id"]))
            ms += self.r["times"].between(10, 90)
            if not found:
                self.later("stamp-pay", "sp-1", ms, "apply", "no card ready want=%s account=%s" % (want["id"], want["account"]))
                continue
            card = found[0]
            card["state"] = "used"
            short = want["total"] < VALUE
            tags = ["rest"] if short else []
            if short:
                self.by_id[want["account"]]["faults"].add("rest")
                tags += ["before-oldest"] if day - 1 < NEW_DAY else []
            elif day > NEW_DAY:
                tags += ["after-oldest"]
            pay = {"id": "SP-" + want["id"][3:], "card": card["id"], "account": want["account"], "order": want["order"],
                   "day": want["day"], "total": want["total"], "desk": False, "tags": tags, "ran": day}
            self.payouts[pay["id"]] = pay
            self.used[card["id"]] = pay
            self.later("stamp-pay", "sp-1", ms, "apply", "card put on order payout=%s card=%s account=%s order=%s total=%d value=%d" % (
                pay["id"], card["id"], want["account"], want["order"], want["total"], VALUE), *tags)
            self.incoming.append({"ref": pay["id"], "kind": "payout", "shop": self.by_id[want["account"]]["shop"],
                                  "order": want["order"], "cents": -VALUE, "day": want["day"], "tags": []})

    def cash(self, day):
        ms = self.s.at(day, "01:30") + self.r["times"].between(100, 900)
        taken = sorted([q for q in self.requests if q["asked_on"] < day and q["state"] == "open"], key=lambda q: q["id"])
        made = 0
        for q in taken:
            card = self.cards[q["card"]]
            ms += self.r["times"].between(10, 90)
            if card["id"] not in self.full or card["stamps"] < CARD:
                q["state"] = "refused"
                self.later("stamp-cash", "sm-1", ms, "run", "request refused request=%s card=%s reason=not_full" % (q["id"], card["id"]))
                continue
            if any(p["card"] == card["id"] for p in self.payments.values()):
                q["state"] = "refused"
                self.later("stamp-cash", "sm-1", ms, "run", "request refused request=%s card=%s reason=paid_before" % (q["id"], card["id"]))
                continue
            double = card["id"] in self.used
            ident = "SM-" + q["id"][3:]
            tags = ["twice"] if double else []
            q["state"] = "paid"
            if not double:
                card["state"] = "cashed"
            else:
                self.by_id[q["account"]]["faults"].add("twice")
            self.payments[ident] = {"id": ident, "request": q["id"], "card": card["id"], "account": q["account"], "day": day,
                                    "state": "open", "sent_on": None, "double": double, "desk": False, "tags": tags}
            self.later("stamp-cash", "sm-1", ms, "run", "payment made payment=%s request=%s card=%s cents=%d" % (
                ident, q["id"], card["id"], VALUE), *tags)
            self.incoming.append({"ref": ident, "kind": "cash", "shop": self.by_id[q["account"]]["shop"], "order": "",
                                  "cents": -VALUE, "day": day, "tags": tags})
            made += 1
        self.later("stamp-cash", "sm-1", ms + 20, "run", "run finished requests=%d made=%d" % (len(taken), made))

    def send(self, day):
        if weekday(day) not in PAY_DAYS:
            return
        rows = [p for p in self.payments.values() if p["state"] == "open" and p["day"] <= day]
        for p in rows:
            p["state"], p["sent_on"] = "sent", day
        self.later("stamp-cash", "sm-1", self.s.at(day, "06:00") + self.r["times"].between(100, 9000), "send",
                   "money run sent payments=%d cents=%d" % (len(rows), len(rows) * VALUE))

    def void(self, day):
        ms = self.s.at(day, "01:50") + self.r["times"].between(100, 900)
        rows = sorted((c for c in self.cancels if c["day"] < day and not c["done"]), key=lambda c: c["buy"]["id"])
        for cancel in rows:
            cancel["done"] = True
            buy = cancel["buy"]
            account = buy["account"]
            filling = next((c for c in reversed(self.of[account]) if c["state"] == "open"), None)
            right = []
            for ident, n in buy["parts"]:
                card = self.cards[ident]
                right.append((filling if card["state"] in ("used", "cashed") else card, n))
            ms += self.r["times"].between(10, 90)
            if filling is None:
                self.later("stamp-void", "sv-1", ms, "run", "no card to take from buy=%s order=%s" % (buy["id"], buy["order"]))
                continue
            stamps = min(buy["stamps"], filling["stamps"])
            wrong = any(c is not filling for c, _ in right)
            tags = ["void"] if wrong else []
            take = {"id": self.number("TK"), "buy": buy, "card": filling["id"], "stamps": stamps, "day": day, "tags": tags, "asked": cancel["day"],
                    "right": [(c["id"], n) for c, n in right]}
            self.takes.append(take)
            filling["stamps"] -= stamps
            if wrong:
                self.by_id[account]["faults"].add("void")
                self.s.mark(filling["id"], "void")
                for c, _ in right:
                    if c is not filling:
                        self.s.mark(c["id"], "void")
                self.s.mark(buy["id"], "void")
            self.later("stamp-void", "sv-1", ms, "run", "stamps taken buy=%s order=%s card=%s stamps=%d" % (
                buy["id"], buy["order"], filling["id"], stamps), *tags)
            self.incoming.append({"ref": take["id"], "kind": "void", "shop": buy["shop"], "order": buy["order"],
                                  "cents": -stamps * STAMP, "day": day, "tags": tags})
        self.later("stamp-void", "sv-1", ms + 30, "run", "run finished cancelled=%d" % len(rows))

    def book(self, day):
        ms = self.s.at(day, "03:10") + self.r["times"].between(100, 900)
        rows = sorted([i for i in self.incoming if i["day"] < day and "entry" not in i], key=lambda i: (i["day"], i["ref"]))
        for row in rows:
            ms += self.r["times"].between(3, 20)
            row["entry"] = {"id": self.number("SE"), "shop": row["shop"], "kind": row["kind"], "ref": row["ref"],
                            "order": row["order"], "cents": row["cents"], "day": row["day"], "statement": None,
                            "tags": list(row["tags"]), "booked": day}
            self.entries.append(row["entry"])
        for row in rows:
            entry = row["entry"]
            late = entry["day"] < self.monday(day) - (7 if weekday(day) == 0 else 0)  # its week has had its statement
            if late:
                entry["tags"] += ["late"] + (["before-txn"] if day < NEW_DAY else [])
            if day >= NEW_DAY:
                entry["logtags"] = entry["tags"] + (["after-txn"] if not late else [])
            else:
                entry["logtags"] = entry["tags"]
        ms = self.s.at(day, "03:10") + 2000
        for row in rows:
            entry = row["entry"]
            ms += self.r["times"].between(3, 20)
            self.later("stamp-books", "sb-1", ms, "book", "entry booked entry=%s kind=%s ref=%s shop=%s cents=%d day=%s" % (
                entry["id"], entry["kind"], entry["ref"], entry["shop"], entry["cents"], self.s.day(entry["day"])),
                *entry["logtags"])
        self.later("stamp-books", "sb-1", ms + 30, "book", "run finished made=%d" % len(rows))
        ms = self.s.at(day, "03:20") + 500
        rows = sorted([b for b in self.bonus_in if b["day"] < day and "entry" not in b], key=lambda b: (b["day"], b["card"]))
        for row in rows:
            ms += self.r["times"].between(3, 20)
            row["entry"] = {"id": self.number("SX"), "shop": row["shop"], "card": row["card"], "day": row["day"], "statement": None}
            self.bonus_entries.append(row["entry"])
            self.later("stamp-bonus", "so-1", ms, "book", "bonus booked entry=%s card=%s shop=%s cents=50 day=%s" % (
                row["entry"]["id"], row["card"], row["shop"], self.s.day(row["day"])))

    @staticmethod
    def monday(day):
        return day - weekday(day)

    def close(self, day, rows, prefix, job, host, statements):
        ms = self.s.at(day, "07:00") + self.r["times"].between(100, 9000)
        for shop in sorted(SHOPS):
            found = [e for e in rows if e["shop"] == shop and e["statement"] is None and day - 7 <= e["day"] < day]
            if not found:
                continue
            ident = "%s-%s-%s" % (prefix, shop, self.s.day(day - 7).replace("-", ""))
            cents = sum(e.get("cents", 50) for e in found)
            statements.append((ident, shop, day - 7, cents, day))
            for e in found:
                e["statement"] = ident
            ms += 40
            self.later(job, host, ms, "statement", "statement sent statement=%s cents=%d" % (ident, cents))

    def counted(self):
        """The count of each day, of what had arrived on it."""
        for day in range(FIRST, 0):
            total = sum(b["stamps"] for at, b in self.moved if self.s.stamp(at)[:10] == self.s.day(day))
            self.count_rows.append((day, total))
            self.log("stamp-counts", "sc-1", day, "23:40", ("count", "counted day=%s stamps=%d" % (self.s.day(day), total)))

    # -- what customers do ------------------------------------------------------------------------

    def ask(self, account, day, amount, unit, via, at):
        order = self.order()
        account["orders"].add(order)
        return {"order": order, "account": account["id"], "shop": account["shop"], "amount": amount, "unit": unit, "via": via,
                "day": day, "at": at, "came": day}

    def shopping(self, day):
        r = self.r["orders"]
        found = []
        for _ in range(r.between(165, 195) if weekday(day) != 6 else r.between(40, 60)):
            account = r.pick(self.accounts)
            if account["dead"]:
                continue
            at = self.s.at(day, "07:00") + r.between(0, 14 * HOUR)
            stamps = r.between(30, 60) if account["saver"] and r.chance(0.6) else r.between(1, 14)
            shop = account["shop"]
            if shop in TILLS and day >= TILL_DAY and r.chance(0.55):
                sale = self.ask(account, day, stamps * STAMP, "cents", "till", at)
                sale["came"] = day + ((2 - weekday(day)) % 7 or 7)  # the Wednesday after
                sale["at"] = self.s.at(sale["came"], "13:00") + r.between(0, HOUR)
                self.tills.append(sale)
                continue
            if shop in SOUTH and day >= DOOR_DAY and r.chance(0.3):
                found.append(self.ask(account, day, r.between(3, 25), "stamps", "door", at))
            elif r.chance(0.1):
                found.append(self.ask(account, day, stamps * STAMP, "cents", "door", at))
            else:
                amount = stamps * STAMP
                if day >= ODD_DAY and account["rounds"] and r.chance(0.8):
                    amount -= r.between(1, 9)  # the app rounds the order up: what is left of the last ten cents
                found.append(self.ask(account, day, amount, "cents", "app", at))
        arrived = [t for t in self.tills if t["came"] == day and not self.by_id[t["account"]]["dead"]]
        for ask in sorted(found + arrived, key=lambda a: a["at"]):
            ask["id"] = self.number("SA")
            self.queue.append(ask)

    def ready(self, account, day):
        return [c for c in self.of.get(account, []) if c["state"] == "full" and c["full_on"] <= day]

    def wanting(self, day):
        r, q = self.r["wants"], self.r["requests"]
        for account in self.accounts:
            if account["dead"]:
                continue
            cards = self.ready(account["id"], day)
            wanted = False
            if cards and r.chance(0.3):
                small = day >= SMALL_DAY and r.chance(0.42)
                total = r.between(15, 54) * 10 if small else r.between(150, 900) * 10
                order = self.order()
                account["orders"].add(order)
                self.wants.append({"id": self.number("SW"), "account": account["id"], "order": order, "total": total, "day": day,
                                   "done": False})
                wanted = True
                if day >= BUTTON_DAY and q.chance(0.15):
                    self.request(account, cards[0], day)
                    continue
            if wanted:
                continue
            # the card went on an order before, and the app still shows it
            paid = [c for c in self.of.get(account["id"], []) if c["state"] == "used" and c["id"] in self.used
                    and self.used[c["id"]]["day"] == day - 1]
            if paid and day >= BUTTON_DAY and q.chance(0.25):
                self.request(account, paid[0], day)
            elif cards and q.chance(0.17 if day >= BUTTON_DAY else 0.03):
                self.request(account, cards[-1], day)
            elif day >= BUTTON_DAY and q.chance(0.02):
                half = [c for c in self.of.get(account["id"], []) if c["state"] == "open" and c["stamps"] > 40]
                if half:
                    self.request(account, half[0], day)

    def request(self, account, card, day):
        if any(q["card"] == card["id"] for q in self.requests):
            return
        self.requests.append({"id": self.number("SQ"), "card": card["id"], "account": account["id"], "asked_on": day,
                              "state": "open"})

    def cancelling(self, day):
        r = self.r["cancels"]
        busy = {w["account"] for w in self.wants if w["day"] >= day - 1} | {q["account"] for q in self.requests if q["asked_on"] >= day - 1}
        busy |= {a["account"] for a in self.queue}
        if day >= CANCEL_DAY:
            found = [b for b in self.buys.values() if day - 12 <= b["day"] <= day - 1 and not b["till"] and b["stamps"]
                     and not b["fault"] and b["account"] not in busy and not self.by_id[b["account"]]["dead"]
                     and self.of[b["account"]][-1]["state"] == "open" and self.of[b["account"]][-1]["stamps"] >= b["stamps"]]
            wrong = [b for b in found if any(i != self.of[b["account"]][-1]["id"] and self.cards[i]["state"] == "full"
                                             for i, _ in b["parts"])]
            right = [b for b in found if all(i == self.of[b["account"]][-1]["id"] for i, _ in b["parts"])]
            chosen = [r.pick(wrong) for _ in range(min(len(wrong), r.between(3, 5)))] + [r.pick(right) for _ in range(4)]
        else:
            found = [b for b in self.buys.values() if b["day"] == day - 1 and not b["till"] and b["stamps"]
                     and b["account"] not in busy and not self.by_id[b["account"]]["dead"]
                     and [i for i, _ in b["parts"]] == [self.of[b["account"]][-1]["id"]] and self.of[b["account"]][-1]["state"] == "open"]
            chosen = [r.pick(found) for _ in range(r.between(2, 4))] if found else []
        for buy in chosen:
            account = self.by_id[buy["account"]]
            if account["dead"]:
                continue
            account["dead"] = True
            who = "customer" if day >= CANCEL_DAY else "desk"
            self.cancels.append({"order": buy["order"], "day": day, "by": who, "buy": buy, "done": False})
            self.log("stamp-void", "sv-1", day, "1%d:00" % r.between(0, 7), ("feed", "cancel taken order=%s by=%s" % (buy["order"], who)))

    # -- the desk ---------------------------------------------------------------------------------

    def desk(self):
        r = self.r["desk"]
        spoiled = [b for b in self.buys.values() if b["fault"] and b["day"] <= -4]
        for fault in ("leftover", "units"):
            for buy in [b for b in spoiled if b["fault"] == fault][3::17][:4]:
                extra = {"id": self.number("SD"), "account": buy["account"], "shop": buy["shop"], "order": buy["order"],
                         "stamps": buy["right"] - buy["stamps"], "day": r.between(-3, -1), "parts": [], "corrects": buy["id"]}
                self.put(extra, extra["stamps"], extra["day"])
                buy["desk"] = extra
                self.s.mark(extra["id"])
        short = [p for p in self.payouts.values() if p["total"] < VALUE and p["day"] <= -4]
        for pay in short[2::7][:4]:
            pay["desk"] = True
        sent = [p for p in self.payments.values() if p["double"] and p["state"] == "sent"]
        for pay in sent[1::3][:2]:
            pay["desk"] = True

    def write(self):
        s, day = self.s, self.s.day
        buy, pay, cash, void, books, bonus, counts = (self.stores[m[1]] for m in MODULES)
        extras = [b["desk"] for b in self.buys.values() if b.get("desk")]
        for b in list(self.buys.values()) + extras:
            buy.execute("INSERT INTO buys VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                b["id"], b["order"], b["account"], b["shop"], b["stamps"], day(b["day"]), day(b.get("made_on", b["day"])),
                b.get("corrects"), DESK if b.get("corrects") else "run"))
            void.execute("INSERT INTO buys VALUES (?, ?, ?, ?)", (b["id"], b["order"], b["account"], b["stamps"]))
            for card, n in b["parts"]:
                buy.execute("INSERT INTO parts VALUES (?, ?, ?)", (b["id"], card, n))
                void.execute("INSERT INTO parts VALUES (?, ?, ?)", (b["id"], card, n))
                if b.get("fault"):
                    s.mark(card, b["fault"])
                    s.mark("%s %s" % (b["id"], card), b["fault"])
            if b.get("fault"):
                s.mark(b["id"], b["fault"])
        for c in self.cards.values():
            full_on = None if c["full_on"] is None or c["state"] == "open" else day(c["full_on"])
            row = (c["id"], c["account"], c["stamps"], c["state"], full_on)
            buy.execute("INSERT INTO cards VALUES (?, ?, ?, ?, ?)", row)
            void.execute("INSERT INTO cards VALUES (?, ?, ?, ?, ?)", row)
        for ident, (card, full_on) in self.full.items():
            state = card["state"] if card["state"] in ("used", "cashed") else "ready" if card["state"] == "full" else "open"
            pay.execute("INSERT INTO full_cards VALUES (?, ?, ?, ?)", (ident, card["account"], day(full_on), state))
            cash.execute("INSERT INTO cards VALUES (?, ?, ?, ?)", (ident, card["account"], CARD, day(full_on)))
        number = 0
        for p in self.payouts.values():
            pay.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?)", (
                p["id"], p["card"], p["account"], p["order"], VALUE, day(p["day"])))
            cash.execute("INSERT INTO used VALUES (?, ?, ?, ?, NULL)", (p["card"], p["id"], p["order"], day(p["day"])))
            if p["total"] < VALUE:
                s.mark(p["id"], *p["tags"])
                s.mark("%s %s" % (p["card"], p["id"]), "rest")
                s.mark(p["card"], "rest")
                if p["desk"]:
                    pay.execute("INSERT INTO rest VALUES (?, ?, ?, ?, 'open', ?)", (
                        p["id"], p["account"], VALUE - p["total"], day(-1), DESK))
            else:
                s.mark(p["id"], *p["tags"])
        for q in self.requests:
            state = q["state"]
            cash.execute("INSERT INTO requests VALUES (?, ?, ?, ?, ?)", (q["id"], q["card"], q["account"], day(q["asked_on"]), state))
        for p in self.payments.values():
            cash.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?)", (
                p["id"], p["request"], p["card"], VALUE, day(p["day"]), p["state"],
                None if p["sent_on"] is None else day(p["sent_on"])))
            if p["double"]:
                s.mark(p["id"], "twice")
                s.mark(p["request"], "twice")
                s.mark(p["card"], "twice")
                s.mark("%s %s" % (p["card"], self.used[p["card"]]["id"]), "twice")
                if p["desk"]:
                    cash.execute("INSERT INTO recoveries VALUES (?, ?, ?, 'open', ?)", (p["id"], VALUE, day(-1), DESK))
        for c in self.cancels:
            void.execute("INSERT INTO cancels VALUES (?, ?, ?)", (c["order"], day(c["day"]), c["by"]))
        for t in self.takes:
            void.execute("INSERT INTO taken VALUES (?, ?, ?, ?, ?)", (t["id"], t["buy"]["id"], t["card"], t["stamps"], day(t["day"])))
            s.mark(t["id"], *t["tags"])
        for i in self.incoming:
            books.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (
                i["ref"], i["kind"], i["shop"], i["order"], i["cents"], day(i["day"])))
            if "late" in i.get("entry", {}).get("tags", ()):
                s.mark("%s %s" % (i["ref"], i["kind"]), "late")
        by_hand = [(b["desk"]["id"], b["shop"], b["order"], b["desk"]["stamps"] * STAMP, b["desk"]["day"])
                   for b in self.buys.values() if b.get("desk")]
        by_hand += [(p["id"], self.by_id[p["account"]]["shop"], "", VALUE, -1) for p in self.payments.values()
                    if p["double"] and p["desk"]]
        rows = list(self.entries) + [{"id": self.number("SE"), "shop": shop, "kind": "correction", "ref": ref, "order": order,
                                      "cents": cents, "day": when, "statement": None, "tags": []}
                                     for ref, shop, order, cents, when in by_hand]
        for e in rows:
            books.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                e["id"], e["shop"], e["kind"], e["ref"], e["order"], e["cents"], day(e["day"]), e["statement"]))
            s.mark(e["id"], *e["tags"])
        for ident, shop, start, cents, sent in self.statements:
            books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, day(start), cents, day(sent)))
        for b in self.bonus_in:
            bonus.execute("INSERT INTO incoming VALUES (?, ?, 50, ?)", (b["card"], b["shop"], day(b["day"])))
        for e in self.bonus_entries:
            bonus.execute("INSERT INTO entries VALUES (?, ?, ?, 50, ?, ?)", (e["id"], e["shop"], e["card"], day(e["day"]), e["statement"]))
        for ident, shop, start, cents, sent in self.bonus_statements:
            bonus.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, day(start), cents, day(sent)))
        for seq, (at, b) in enumerate(sorted(self.moved, key=lambda m: (m[0], m[1]["id"])), 1):
            counts.execute("INSERT INTO movements VALUES (?, ?, ?, ?, ?)", (seq, b["id"], b["stamps"], day(b["day"]), s.stamp(at)))
            self.later("stamp-counts", "sc-1", at + 900, "feed", "movement taken seq=%d ref=%s stamps=%d sold_on=%s" % (
                seq, b["id"], b["stamps"], day(b["day"])), *b["tags"])
        for when, total in self.count_rows:
            counts.execute("INSERT INTO counts VALUES (?, ?)", (day(when), total))
        for store in self.stores.values():
            store.commit()

    def run(self):
        self.statements, self.bonus_statements, self.count_rows = [], [], []
        for day in range(FIRST, 1):
            self.add(day)
            self.apply(day)
            self.cash(day)
            self.void(day)
            self.book(day)
            if weekday(day) == 0:
                self.close(day, self.entries, "ST", "stamp-books", "sb-1", self.statements)
                self.close(day, self.bonus_entries, "BS", "stamp-bonus", "so-1", self.bonus_statements)
            self.send(day)
            if day < 0:
                self.shopping(day)
                self.wanting(day)
                self.cancelling(day)
        self.counted()
        self.desk()
        self.write()


def background(s):
    hosts = (("sa-1", "stamp-buy"), ("sp-1", "stamp-pay"), ("sm-1", "stamp-cash"), ("sv-1", "stamp-void"), ("sb-1", "stamp-books"),
             ("so-1", "stamp-bonus"), ("sc-1", "stamp-counts"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 3):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("stamp-buy", "sa-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "asks taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("stamp-books", "sb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def reports(s, w):
    """The numbered list of HB-2660: [(text, fault or None)], each from an account with nothing else behind it."""
    used = set()
    by_id = w.by_id
    lines = []

    def pick(rows, account, faults, test):
        found = next(x for x in rows if account(x) not in used and by_id[account(x)]["faults"] == faults and test(x))
        used.add(account(found))
        return found

    buys = sorted(w.buys.values(), key=lambda b: b["id"])
    pays = sorted(w.payouts.values(), key=lambda p: p["id"])
    money = sorted(w.payments.values(), key=lambda p: p["id"])
    asks = sorted(w.requests, key=lambda q: q["id"])
    takes = sorted(w.takes, key=lambda t: t["id"])
    acc = lambda x: x["account"]
    taken_of = lambda t: t["buy"]["account"]

    def leftover(test=lambda b: True):
        b = pick(buys, acc, {"leftover"}, lambda b: b["fault"] == "leftover" and not b["desk"] and -7 <= b["day"] <= -2
                 and b["stamps"] >= 2 and test(b))
        return b

    b = leftover()
    lines.append(("Order %s, the app said %d stamps with it, the card went up by %d." % (b["order"], b["right"], b["stamps"]),
                  "leftover"))

    def door(test):
        b = pick(buys, acc, {"units"}, lambda b: b["fault"] == "units" and not b["desk"] and b["day"] <= -2 and test(b))
        return b

    b = door(lambda b: b["amount"] >= 20)
    lines.append(("Order %s, gave the man at the door money for %d stamps on %s, it is on the slip. The card went up by %d." % (
        b["order"], b["amount"], s.day(b["day"]), b["stamps"]), "units"))
    p = pick(pays, acc, {"rest"}, lambda p: p["total"] < VALUE and not p["desk"] and -10 <= p["day"] <= -3)
    lines.append(("Account %s, put her full card on order %s, a small one, and tells us the rest of it just vanished." % (
        p["account"], p["order"]), "rest"))
    q = pick(money, acc, set(), lambda p: p["sent_on"] == 0)
    lines.append(("Account %s, asked for money for a full card on %s and there is nothing on his bank." % (
        q["account"], s.day(q["day"] - 1)), None))
    p = pick(money, acc, {"twice"}, lambda p: p["double"] and not p["desk"] and p["state"] == "sent")
    lines.append(("Account %s, got 5.50 on her bank for a card that also came off order %s. She rang to say so herself." % (
        p["account"], w.used[p["card"]]["order"]), "twice"))

    def cancelled(test):
        return pick(takes, taken_of, {"void"}, lambda t: t["tags"] and t["day"] >= -6 and test(t))

    t = cancelled(lambda t: True)
    lines.append(("Order %s was called off. The full card of %s still counts %d, the new one went down." % (
        t["buy"]["order"], t["buy"]["account"], CARD), "void"))
    missed = [e for e in w.entries if "late" in e["tags"] and e["kind"] == "sale"]
    shop_day = lambda shop, days: next(e for e in missed if e["shop"] == shop and e["day"] in days)
    e = shop_day("gouda", range(-12, -6))
    lines.append(("Shop in Gouda: the sales on our till of %s are on no statement." % s.day(e["day"]), "late"))
    used_shops = set()
    p = pick(pays, acc, set(), lambda p: p["total"] >= VALUE and p["day"] >= -6 and by_id[p["account"]]["shop"] not in TILLS)
    lines.append(("Account %s, saved 5.00 and 5.50 came off order %s. Is that a mistake of ours?" % (p["account"], p["order"]), None))
    b = leftover(lambda b: b["shop"] != "breda")
    lines.append(("Order %s, rounded up to stamps when ordering, one short of what was promised." % b["order"], "leftover"))
    p = pick(pays, acc, {"rest"}, lambda p: p["total"] < VALUE and not p["desk"] and p["day"] >= -6 and p["total"] <= 480)
    lines.append(("Order %s, a card worth 5.50 went on it and the order was %s. What happened to the rest?" % (
        p["order"], euro(p["total"])), "rest"))
    t = pick(takes, taken_of, set(), lambda t: not t["tags"] and t["day"] >= -6 and t["stamps"] >= 3)
    lines.append(("Order %s was called off and the card of %s went down by %d, why?" % (
        t["buy"]["order"], t["buy"]["account"], t["stamps"]), None))
    b = door(lambda b: b["amount"] < 10)
    lines.append(("Order %s, bought %d stamps at the door, not one of them is on a card." % (b["order"], b["amount"]), "units"))
    sale = next(a for a in w.tills if a["shop"] == "zwolle" and -4 <= a["day"] <= -3 and a["account"] not in used
                and not by_id[a["account"]]["faults"])
    used.add(sale["account"])
    lines.append(("Shop in Zwolle: we sold stamps on %s and they are not on a statement of ours." % s.day(sale["day"]), None))
    b = leftover(lambda b: b["shop"] != "delft")
    lines.append(("Account %s, order %s: she counted, and there is a stamp less than the app showed." % (b["account"], b["order"]),
                  "leftover"))
    p = pick(money, acc, {"twice"}, lambda p: p["double"] and not p["desk"])
    lines.append(("Order %s, the customer reports that the discount came off and the money came too. Can he keep both?" %
                  w.used[p["card"]]["order"], "twice"))
    t = cancelled(lambda t: True)
    lines.append(("Account %s, called off order %s, and now the card she is saving on is emptier than it should be." % (
        t["buy"]["account"], t["buy"]["order"]), "void"))
    q = pick(asks, acc, set(), lambda q: q["state"] == "refused" and not any(p["card"] == q["card"] for p in money))
    lines.append(("Account %s, pressed the button for money on %s and got a no." % (q["account"], s.day(q["asked_on"])), None))
    p = pick(pays, acc, {"rest"}, lambda p: p["total"] < VALUE and not p["desk"] and p["day"] <= -9)
    lines.append(("Order %s, finds his card was worth more than the whole order and he saw none of the difference." % p["order"],
                  "rest"))
    e = shop_day("zwolle", range(-17, -4))
    lines.append(("Shop in Zwolle: till sales of %s, the money is in our drawer and on no statement." % s.day(e["day"]), "late"))
    p = pick(pays, acc, set(), lambda p: p["total"] >= 900 and p["day"] >= -12 and by_id[p["account"]]["shop"] not in TILLS)
    lines.append(("Order %s, used a full card on an order of %s and is after the rest of the card." % (
        p["order"], euro(p["total"])), None))
    return lines


def tracker(s, lines, w):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    by_hand_buys = sorted(b["desk"]["id"] for b in w.buys.values() if b.get("desk"))
    by_hand_rest = sorted(p["id"] for p in w.payouts.values() if p["desk"])
    by_hand_back = sorted(p["id"] for p in w.payments.values() if p["desk"] and p["double"])
    s.ticket(2660, "bug", "open", s.at(-3, "09:10"), "The stamps, from customers and shops",
             "One list, I add to it as they come in.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:20"),
               "Money that disappears from a card: I bet on the release of stamp-pay the other day, the oldest full card first. It "
               "changed the card that is picked for an order."),
              ("Sanne de Wit", s.at(-2, "10:05"),
               "The shops think it started with the new ledger release, one transaction for the whole run. If that run halts "
               "halfway nothing of it is there."),
              ("Sanne de Wit", s.at(-1, "09:50"),
               "Some I could not leave waiting, I did them by hand: stamps %s, the rest of a card for %s, and got the money in again from %s "
               "with its debit. Booked at the shops too. Those are done." % (
                   ", ".join(by_hand_buys), ", ".join(by_hand_rest), ", ".join(by_hand_back))),
              ("Sanne de Wit", s.at(-1, "16:30"), "Twenty now. Not all one thing if you ask me, and some are probably as they "
               "should be. I want to answer each of them.")])
    s.ticket(2661, "task", "done", s.at(-14, "10:00"), "Round up at the checkout into savings stamps",
             "The app offers to round the order up, and the difference goes into stamps.",
             [("Mirela Dobre", s.at(-9, "00:15"), "On. What is left over at the end we give as a whole stamp, on us.")])
    s.ticket(2662, "task", "done", s.at(-16, "14:00"), "No smallest order any more",
             "From Tuesday of next week a basket of any size is taken, to win the small top-up orders.",
             [("Mirela Dobre", s.at(-11, "00:15"), "Set. A card can go on any of them. Nothing of a card may get lost: what the order "
               "does not take goes to the customer's bank.")])
    s.ticket(2663, "task", "done", s.at(-15, "09:30"), "Customers cancel their own orders",
             "Until the order leaves the hall, which can be days after they placed it. Fewer calls for the desk.",
             [("Sander Kuipers", s.at(-10, "07:00"), "Live. The stamps job takes them over like the ones of the desk.")])
    s.ticket(2664, "task", "done", s.at(-13, "11:15"), "A button for the money of a full card",
             "Customers ring to have a card paid out. The app gets a button.",
             [("Mirela Dobre", s.at(-8, "00:20"), "Button is on. It shows the full cards of the account until the next night.")])
    s.ticket(2665, "task", "done", s.at(-12, "10:40"), "The drivers in the south sell stamps at the door",
             "Tilburg drivers get devices from the start of next week, the ones that were in the cupboard.",
             [("Sander Kuipers", s.at(-7, "06:30"), "Handed out. They show the number of stamps on screen and send what they show.")])
    s.ticket(2666, "task", "done", s.at(-22, "15:00"), "Gouda and Zwolle join with their own tills",
             "Both shops keep their tills for now. Stamps sold there reach us too.",
             [("Noor Haddou", s.at(-18, "08:00"), "Connected. The tills send once a week, on Wednesday, what they sold since the "
               "last time.")])
    s.ticket(2667, "task", "open", s.at(-6, "13:30"), "Stamp money for the quarterly figures",
             "On %s I take the cards, the payments and the accounts of the shops out of the stores as they stand then. Whatever a "
             "customer or a shop is still owed ends up in the figures that way." % s.day(5))
    s.ticket(2668, "task", "open", s.at(-5, "09:45"), "Gouda and Zwolle pay their share of the interest too",
             "From %s the tills send the bonus of the cards of their own shops too, once a week like the sales." % s.day(4),
             [("Noor Haddou", s.at(-2, "14:10"), "The feed is ready. The bonus books should not need anything.")], links=(2666,))
    s.ticket(2669, "task", "done", s.on("2026-02-23T09:00"), "A statement with old lines on it",
             "A shop asked why a statement had a line of a sale from weeks earlier. A statement should be about its week.",
             [("Noor Haddou", s.on("2026-02-23T11:30"), "It is now: one week a statement. Nothing comes in that late, the feeds are "
               "there the same night.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("stamp-buy", CO, "1.0.0", "stamps: buy them with an order", "Mirela Dobre", -62, -60)
    out("stamp-pay", CO, "1.0.0", "stamps: pay with a full card", "Mirela Dobre", -61, -59)
    out("stamp-cash", SW, "1.0.0", "stamps: money for a full card", "Sander Kuipers", -55, -54)
    out("stamp-void", SW, "1.0.0", "stamps: cancelled orders lose their stamps", "Sander Kuipers", -53, -52)
    out("stamp-books", LS, "1.0.0", "stamps: what the shops hold", "Noor Haddou", -52, -51)
    out("stamp-bonus", LS, "1.0.0", "stamps: the interest of full cards", "Noor Haddou", -45, -44)
    out("stamp-counts", LS, "1.0.0", "stamps: count what is sold", "Noor Haddou", -40, -39)
    out("stamp-buy", CO, "1.1.0", UNITS, "Mirela Dobre", -34, -33)
    out("stamp-void", SW, "1.1.0", FALLBACK, "Sander Kuipers", -32, -31)
    out("stamp-books", LS, "1.1.0", WEEK, "Noor Haddou", -28, -27)
    out("stamp-bonus", LS, "1.1.0", BONUS_WEEK, "Noor Haddou", -28, -27)
    out("stamp-buy", CO, "1.2.0", ODD, "Mirela Dobre", -26, -25)
    out("stamp-cash", SW, "1.1.0", CAME_BACK, "Sander Kuipers", -23, -22)
    out("stamp-pay", CO, "1.1.0", ANY_ORDER, "Mirela Dobre", -21, -20)
    out("stamp-books", LS, "1.2.0", ONE_GO, "Noor Haddou", -8, NEW_DAY, "rel-txn")
    out("stamp-pay", CO, "1.2.0", OLDEST, "Mirela Dobre", -8, NEW_DAY, "rel-oldest")

    def setting(job, day, key, value, who, remark):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "00:05"), key, value, who, remark)

    setting("stamp-books", TILL_DAY, "till_shops", "gouda,zwolle", "Noor Haddou", "HB-2666")
    setting("stamp-pay", SMALL_DAY, "min_order_cents", 0, "Mirela Dobre", "HB-2662")
    setting("stamp-void", CANCEL_DAY, "self_cancel", True, "Sander Kuipers", "HB-2663")
    setting("stamp-buy", ODD_DAY, "round_up", True, "Mirela Dobre", "HB-2661")
    setting("stamp-cash", BUTTON_DAY, "app_button", True, "Mirela Dobre", "HB-2664")
    setting("stamp-buy", DOOR_DAY, "door_sales_south", True, "Sander Kuipers", "HB-2665")


def first_days(w):
    """{fault: the days that can be called its first}, from what happened. The first of them is the one of the reference: the
    day of the sale or the order, or of the night run for money and cancelled stamps. The others are the day of the ask behind
    that run, the night that booked it and, for the books, the first statement that leaves it out."""
    found = {}
    for name in ("leftover", "units"):
        spoiled = [b for b in w.buys.values() if b["fault"] == name]
        found[name] = (min(b["day"] for b in spoiled), min(b["made_on"] for b in spoiled))
    small = [p for p in w.payouts.values() if "rest" in p["tags"]]
    found["rest"] = (min(p["day"] for p in small), min(p["ran"] for p in small))
    asked = {q["id"]: q["asked_on"] for q in w.requests}
    double = [p for p in w.payments.values() if p["double"]]
    found["twice"] = (min(p["day"] for p in double), min(asked[p["request"]] for p in double))
    moved = [t for t in w.takes if t["tags"]]
    found["void"] = (min(t["day"] for t in moved), min(t["asked"] for t in moved))
    late = [e for e in w.entries if "late" in e["tags"]]
    booked = min(e["booked"] for e in late)
    found["late"] = (min(e["day"] for e in late), booked, booked + -weekday(booked) % 7)
    return {name: tuple(dict.fromkeys(days)) for name, days in found.items()}


def build(s):
    w = World(s)
    w.run()
    background(s)
    lines = reports(s, w)
    tracker(s, lines, w)
    releases(s)
    ledger = "ledger_service/stamp_books/statement.py"
    since = first_days(w)
    for name, repo, subject, path in (("leftover", CO, ODD, _ADD), ("units", CO, UNITS, _ADD), ("rest", CO, ANY_ORDER, _APPLY),
                                      ("twice", SW, CAME_BACK, _CASH), ("void", SW, FALLBACK, _VOID), ("late", LS, WEEK, ledger)):
        s.fault(name, (repo, subject, [path]), tuple(s.day(d) for d in since[name]), (name,))
    s.lead("oldest", "release 1.2.0 of stamp-pay, the oldest full card first", r"oldest|stamp-pay 1\.2",
           ["before-oldest", "after-oldest", "rel-oldest"])
    s.lead("txn", "the books release, one transaction a night (stamp-books 1.2.0)", r"transaction|stamp-books 1\.2|books release",
           ["before-txn", "after-txn", "rel-txn"])
    s.neighbour(LS, BONUS_WEEK)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
    s.sheet("asks", "buy,amount,unit\n" + "".join("%s,%d,%s\n" % (b["id"], b["amount"], b["unit"])
                                                  for b in sorted(w.buys.values(), key=lambda b: b["id"]) if b["fault"]))
    s.sheet("totals", "payout,total\n" + "".join("%s,%d\n" % (p["id"], p["total"])
                                                 for p in sorted(w.payouts.values(), key=lambda p: p["id"]) if p["total"] < VALUE))


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_COUNTED = ("a number of stamps or cents in a row of the fault is also a running number of the counts store: the arrival it "
            "leads to has nothing to do with the fault")
_FILLED = "the day a card in these rows filled up, which is no doing of this fault"
_SPENT = "the day a card in these rows went on an order, as it should"
_HAND = "the desk put one right by hand that day"
_BOUGHT = "the day the stamps of an order that was cancelled later were bought and booked, rightly at the time"
NOT_SINCE = {
    "leftover": {-30: _COUNTED, -7: _FILLED, -5: _SPENT},
    "units": {-30: _COUNTED, -2: _FILLED, -1: _FILLED},
    "rest": {-30: _COUNTED, -21: _FILLED, -16: _FILLED, -1: _HAND},
    "twice": {-28: _COUNTED, -27: _COUNTED, -19: _FILLED, -17: _FILLED, -12: _FILLED, -9: _SPENT, -1: _HAND},
    "void": {-30: _COUNTED, -21: _BOUGHT, -20: _BOUGHT, -19: _BOUGHT, -16: _FILLED},
    "late": {-30: _COUNTED},
}
