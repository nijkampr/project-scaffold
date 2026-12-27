"""Five faults behind one list of grumbles about gift cards."""

import heapq
import os
import re
import sys
import types

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "gift_sales", "gift-sales", "keeps what was sold in gift cards and what was paid for them"),
    (CO, "gift_pay", "gift-pay", "keeps what is on each gift card and takes payments"),
    (CO, "gift_loads", "gift-loads", "puts money on a gift card that exists"),
    (SW, "gift_settle", "gift-settle", "gives back to a gift card what did not come"),
    (SW, "gift_lapse", "gift-lapse", "lets gift cards run out"),
    (LS, "gift_books", "gift-books", "books what is owed on gift cards, with a statement each week"),
    (LS, "gift_takings", "gift-takings", "adds up the money that came in for gift cards"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_CODE, _INBOX = "checkout_api/gift_pay/code.py", "checkout_api/gift_pay/inbox.py"
_POST, _PMAIN = "checkout_api/gift_pay/post.py", "checkout_api/gift_pay/__main__.py"
_FEED, _LAPSE = "settlement_worker/gift_settle/feed.py", "settlement_worker/gift_lapse/run.py"
_RUN = "settlement_worker/gift_settle/run.py"
_BOOK, _BMAIN = "ledger_service/gift_books/book.py", "ledger_service/gift_books/__main__.py"
_SALE = "checkout_api/gift_sales/sale.py"
TYPED = "pay: read a code however it is typed"
PAID = "books: book a sale at what came in for it"
CALLED = "pay: an order that is called off gives the money back"
CLOSED = "settle: a report is for an order that is open"
RUNOUT = "gift: a card runs out after a year"
LOADS = "gift: money on a card that exists"
MAIL = "sales: the cards go by the new mail service"
ASKED = "pay: say what is left when somebody asks"
STATEMENTS = "books: a statement for each seller"
POSTS = "pay: loads and lapses go on the card at night"
COMMITS = [
    (CO, "2026-01-12T11:00", "Mirela Dobre", "gift: keep what was sold",
     _files(CO, "gift_sales", "sale") + ["config/gift_sales.json"]),
    (CO, "2026-01-13T15:20", "Mirela Dobre", "gift: an account for every card",
     _files(CO, "gift_pay", "code", "inbox", "post", "__main__") + ["config/gift_pay.json"]),
    (SW, "2026-01-15T10:30", "Sander Kuipers", "gift: give back what did not come",
     _files(SW, "gift_settle", "feed", "run", "__main__") + ["config/gift_settle.json"]),
    (LS, "2026-01-16T14:40", "Noor Haddou", "gift: the books of the cards", _files(LS, "gift_books", "book", "__main__")),
    (LS, "2026-01-19T09:15", "Noor Haddou", "gift: what came in for cards each day",
     _files(LS, "gift_takings", "run", "__main__")),
    (SW, "2026-01-22T13:05", "Sander Kuipers", RUNOUT, _files(SW, "gift_lapse", "run", "__main__")),
    (CO, "2026-01-27T11:45", "Mirela Dobre", TYPED, [
        (_CODE, '"""The code of a card, as somebody types it in."""\n',
         '"""The code of a card, as somebody types it in."""\nimport re\n'),
        (_CODE, '    return typed or None\n',
         '    digits = re.sub(r"\\D", "", typed)\n    if not digits:\n        return None\n    return "GC-%06d" % int(digits)\n'),
        ("tests/test_gift_pay.py", "    def test_no_more_than_the_card_has",
         "    def test_however_it_is_typed(self):\n"
         "        for n, code in enumerate((\"gc-001234\", \"GC 00 12 34\", \"1234\")):\n"
         "            self.assertEqual(self.pay(\"PM-%d\" % n, 100, code), \"GC-001234\")\n\n"
         "    def test_no_more_than_the_card_has"),
    ]),
    (LS, "2026-02-03T16:10", "Noor Haddou", PAID, [
        (_BOOK, '    """What a move changes of what we owe."""\n    return move["cents"]\n',
         '    """What a move changes of what we owe. A sale is booked at what was paid for the card: one that was never paid\n'
         '    for is no debt."""\n    if move["kind"] == "load":\n'
         '        sale = sales.execute("SELECT paid_cents FROM sales WHERE card = ?", (move["ref"],)).fetchone()\n'
         '        if sale:\n            return sale["paid_cents"]\n    return move["cents"]\n'),
        ("docs/gift_books.md", "- An entry is what the move is: plus when we owe more, minus when we owe less.\n",
         "- An entry is what the move is: plus when we owe more, minus when we owe less.\n"
         "- A sale is booked at what was paid for the card. That is what the card holds, or nothing where the payment failed:\n"
         "  such a card is no debt.\n"),
        ("tests/test_gift_books.py", "    def test_a_sale_and_a_payment",
         "    def test_a_card_that_was_never_paid_for(self):\n"
         "        self.others.execute(\"INSERT INTO sales VALUES ('GC-000002', 'web', 'private', 2500, 0, '2026-01-15')\")\n"
         "        self.move(\"GM-1\", \"GC-000002\", \"load\", 2500, \"GC-000002\")\n"
         "        self.assertEqual(self.booked(), [(\"load\", 0)])\n\n"
         "    def test_a_sale_and_a_payment"),
    ]),
    (CO, "2026-02-05T10:20", "Mirela Dobre", CALLED, [
        (_INBOX, "def take(conn, message):\n",
         'def cancelled(conn, message):\n'
         '    """message: {"order", "at"}. Gives the order its money back. Returns True when there was something to give."""\n'
         '    order = message["order"]\n'
         '    if conn.execute("SELECT 1 FROM cancels WHERE order_no = ?", (order,)).fetchone():\n        return False\n'
         '    with conn:\n        conn.execute("INSERT INTO cancels VALUES (?, ?)", (order, message["at"]))\n'
         '        hold = conn.execute("SELECT * FROM moves WHERE order_no = ? AND kind = \'hold\' "\n'
         '                            "ORDER BY id", (order,)).fetchone()\n        if hold is None:\n            return False\n'
         '        store.add(conn, hold["card"], "release", -hold["cents"], message["at"][:10], order, hold["ref"])\n'
         '    log.info("released order=%s card=%s cents=%d", order, hold["card"], -hold["cents"])\n    return True\n\n\n'
         'def take(conn, message):\n'),
        (_INBOX, '{"sold": sold, "pay": pay, "asked": asked}', '{"sold": sold, "pay": pay, "cancelled": cancelled, "asked": asked}'),
        ("tests/test_gift_pay.py", "    def test_no_more_than_the_card_has",
         "    def test_an_order_that_is_called_off(self):\n        self.pay()\n"
         "        message = {\"kind\": \"cancelled\", \"order\": \"TG100001\", \"at\": AT}\n"
         "        self.assertEqual([inbox.take(self.conn, message), inbox.take(self.conn, message)], [True, False])\n"
         "        self.assertEqual(store.balance(self.conn, \"GC-001234\"), 5000)\n\n"
         "    def test_no_more_than_the_card_has"),
    ]),
    (SW, "2026-02-11T09:50", "Sander Kuipers", CLOSED, [
        (_FEED, '    conn.execute("INSERT OR IGNORE INTO shorts SELECT ?, ?, ? FROM orders WHERE order_no = ?",\n',
         '    conn.execute("INSERT OR IGNORE INTO shorts SELECT ?, ?, ? FROM orders WHERE order_no = ? "\n'
         '                 "AND state = \'open\'",\n'),
        ("docs/gift_settle.md", "`shorts` has them.\n",
         "`shorts` has them.\n  What is in `shorts` goes back to the cent, so finance can hold the two against each other: a report only counts for\n"
         "  an order that is still open, and by nine every van is in.\n"),
        (_RUN, ('    """Gives back what of an order delivered up to day was reported and is not given back yet. Returns the ids of the\n'
          '    givebacks."""\n'
          '    made = []\n'
          '    with conn:\n'
          '        rows = conn.execute("SELECT * FROM orders WHERE state != \'cancelled\' AND delivered_on <= ? ORDER BY order_no",\n'
          '                            (day,)).fetchall()\n'
          '        for row in rows:\n'
          '            cents = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM shorts WHERE order_no = ?",\n'
          '                                 (row["order_no"],)).fetchone()[0]\n'
          '            given = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM givebacks WHERE order_no = ?",\n'
          '                                 (row["order_no"],)).fetchone()[0]\n'
          '            back = min(cents, row["card_cents"]) - given\n'
          '            if back > 0:\n'
          '                ident = store.next_id(conn)\n'
          '                conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?)", (ident, row["order_no"], back, day))\n'
          '                log.info("settled order=%s back=%d giveback=%s", row["order_no"], back, ident)\n'
          '                made.append(ident)\n'
          '            conn.execute("UPDATE orders SET state = \'settled\' WHERE order_no = ?", (row["order_no"],))\n'),
          ('    """Settles what was delivered up to day. Returns the ids of the givebacks."""\n'
          '    made = []\n'
          '    with conn:\n'
          '        rows = conn.execute("SELECT * FROM orders WHERE state = \'open\' AND delivered_on <= ? ORDER BY order_no",\n'
          '                            (day,)).fetchall()\n'
          '        for row in rows:\n'
          '            cents = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM shorts WHERE order_no = ?",\n'
          '                                 (row["order_no"],)).fetchone()[0]\n'
          '            back = min(cents, row["card_cents"])\n'
          '            if back:\n'
          '                ident = store.next_id(conn)\n'
          '                conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?)", (ident, row["order_no"], back, day))\n'
          '                log.info("settled order=%s back=%d giveback=%s", row["order_no"], back, ident)\n'
          '                made.append(ident)\n'
          '            conn.execute("UPDATE orders SET state = \'settled\' WHERE order_no = ?", (row["order_no"],))\n')),
        ("docs/gift_settle.md", ('- At 21:00 the run gives back what was reported of a delivered order and is not given back yet: a row in `givebacks`\n'
          '  for the order. All of its rows together are never more than the cards paid.\n'),
          ('- At 21:00 the run settles what was delivered: one row in `givebacks` for the order, never more than the cards paid.\n')),
        ("tests/test_gift_settle.py", "    def test_an_order_is_settled_once",
         "    def test_what_is_kept_is_what_goes_back(self):\n        self.delivered()\n        self.short(1)\n        self.back()\n"
         "        self.short(2, 150)\n        kept = self.conn.execute(\"SELECT SUM(cents) FROM shorts\").fetchone()[0]\n"
         "        self.assertEqual(sum(self.back(\"2026-01-22\")), kept)\n\n"
         "    def test_an_order_is_settled_once"),
    ]),
    (CO, "2026-02-17T14:00", "Mirela Dobre", LOADS, _files(CO, "gift_loads", "code", "loads")),
    (CO, "2026-02-18T11:25", "Mirela Dobre", POSTS, [
        (_POST, "def run(conn, day, settle):\n",
         'def loads(conn, source, day):\n'
         '    for row in source.execute("SELECT * FROM loads ORDER BY CAST(substr(id, 4) AS INTEGER)"):\n'
         '        if posted(conn, "load", row["id"]) or not conn.execute("SELECT 1 FROM cards WHERE id = ?", (row["card"],)).fetchone():\n'
         '            continue\n'
         '        store.add(conn, row["card"], "load", row["cents"], day, ref=row["id"])\n'
         '        log.info("put on card=%s cents=%d load=%s", row["card"], row["cents"], row["id"])\n\n\n'
         'def lapses(conn, source, day):\n'
         '    for row in source.execute("SELECT * FROM lapses WHERE state = \'done\' ORDER BY CAST(substr(id, 4) AS INTEGER)"):\n'
         '        if not posted(conn, "lapse", row["id"]):\n'
         '            store.add(conn, row["card"], "lapse", -row["cents"], day, ref=row["id"])\n'
         '            log.info("taken off card=%s cents=%d lapse=%s", row["card"], row["cents"], row["id"])\n\n\n'
         'def run(conn, day, settle, loaded, lapsed):\n'),
        (_POST, "        givebacks(conn, settle, day)\n",
         "        loads(conn, loaded, day)\n        givebacks(conn, settle, day)\n        lapses(conn, lapsed, day)\n"),
        (_PMAIN, "--day 2026-01-31 --givebacks FILE", "--day 2026-01-31 --givebacks FILE --loads FILE --lapses FILE"),
        (_PMAIN, '    night.add_argument("--givebacks", required=True)\n',
         '    night.add_argument("--givebacks", required=True)\n    night.add_argument("--loads", required=True)\n'
         '    night.add_argument("--lapses", required=True)\n'),
        (_PMAIN, "post.run(conn, args.day, read_only(args.givebacks)))",
         "post.run(conn, args.day, read_only(args.givebacks), read_only(args.loads),\n"
         "                                     read_only(args.lapses)))"),
    ]),
    (CO, "2026-02-20T10:05", "Mirela Dobre", ASKED, [
        ("docs/gift_pay.md", "- A message that comes twice does nothing the second time.\n",
         "- Anybody with the code can ask what is left.\n- A message that comes twice does nothing the second time.\n"),
    ]),
    (LS, "2026-02-24T13:30", "Noor Haddou", STATEMENTS, [
        ("ledger_service/gift_books/statement.py", "",
         '"""On a Monday each seller gets what its cards gained and lost in the week before."""\nimport datetime as dt\nimport logging\n\n'
         'log = logging.getLogger("statement")\n\n\ndef close(conn, day):\n    """Returns the ids of the statements."""\n'
         '    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()\n'
         '    rows = conn.execute("SELECT seller, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY seller "\n'
         '                        "ORDER BY seller", (start, day)).fetchall()\n    made = []\n    with conn:\n        for row in rows:\n'
         '            ident = "ST-%s-%s" % (row["seller"], start.replace("-", ""))\n'
         '            if not conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():\n'
         '                conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["seller"], start, row["cents"], day))\n'
         '                log.info("statement sent statement=%s cents=%d", ident, row["cents"])\n'
         '                made.append(ident)\n    return made\n'),
        (_BMAIN, "from . import book, store\n", "from . import book, statement, store\n"),
        (_BMAIN, '    night.add_argument("--sales", required=True)\n',
         '    night.add_argument("--sales", required=True)\n'
         '    sub.add_parser("statement", help="what each seller gets on a Monday").add_argument("--day", required=True)\n'),
        (_BMAIN, '    out.write("%d entries\\n" % len(book.run(conn, read_only(args.cards), read_only(args.sales), args.day)))\n',
         '    if args.command == "statement":\n        out.write("%d statements\\n" % len(statement.close(conn, args.day)))\n'
         '    else:\n        out.write("%d entries\\n" % len(book.run(conn, read_only(args.cards), read_only(args.sales), args.day)))\n'),
        ("docs/gift_books.md", "| `putright` | an entry of the books was wrong; `corrects` says which |\n",
         "| `putright` | an entry of the books was wrong; `corrects` says which |\n\n"
         "On Monday at 07:00 each seller gets a statement in `statements`, the sum of its entries of the week before.\n"),
    ]),
    (CO, "2026-03-02T15:00", "Ilse Verhoeven", MAIL, [
        (_SALE, "    return True\n",
         '    if message["seller"] == "web":\n        log.info("card mailed card=%s service=mail-2", message["card"])\n    return True\n'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "empty", "complain", "short", "refused")
GIVEAWAY = (r'"GC-%06d" % int', r"however it is typed", r'return sale\["paid_cents"\]',
            r"\"AND state = 'open'\"", r"report is for an order that is (still )?open", r"c\.sold_on <= \?", r"ORDER BY id\", \(order,\)\)\.fetchone")

SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
FIRMS = ("veldhof", "brandts", "noordkade", "terlinden")
COUNTER_DAY, COMPANY_DAY, EVENING_DAY, MANY_DAY, MAIL_DAY, TAKINGS_DAY = -11, -10, -8, -7, -6, -5
TOPUP_DAY = -16
VICTIM_DAYS = (-9, -8, -6, -5, -3, -2)
FIRST_CARD, FIRST_SHOP_CARD = 40001, 41001
HOUR, MINUTE = 3600 * 1000, 60 * 1000


SOLD = "the day a card of it was sold, rightly, long before it was charged or run out"
TOPPED = "money was put on a card that later ran out, and booked rightly"
# days a record or a line of a fault can point at that are not its first day
NOT_SINCE = {
    "code": {
        -370: SOLD, -368: SOLD,
        -2: "a load of the web went to the wrong card in the module with the same fault, after payments had long gone wrong",
    },
    "cancel": {-335: SOLD, -303: SOLD},
    "late": {-9: "the order was paid for, rightly, the day before a report of it was lost"},
    "lapse": {-374: SOLD, -16: TOPPED, -14: TOPPED, -13: TOPPED, -12: TOPPED},
}


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def live(s):
    """The released code of the pack, to be played: {"<module>.<file>": the module}, with the lines it logs in "said"."""
    said, found, top = [], {}, "c018_live_%d_%d" % (s.seed, s.again)

    class Heard:
        def __init__(self, module):
            self.module = module

        def info(self, text, *values):
            said.append([self.module, text % values])

    def package(name, parent=None, last=None):
        made = types.ModuleType(name)
        made.__path__ = []
        sys.modules[name] = made
        if parent is not None:
            setattr(parent, last, made)
        return made

    root = package(top)
    for repo, module, _, _ in MODULES:
        pkg = repo.replace("-", "_")
        if not hasattr(root, pkg):
            package(top + "." + pkg, root, pkg)
        inside = package("%s.%s.%s" % (top, pkg, module), getattr(root, pkg), module)
        files = [path for path in s.pack.sources[repo] if path.startswith("%s/%s/" % (pkg, module))]
        first = ("__init__", "store", "code")
        for path in sorted(files, key=lambda p: (os.path.basename(p)[:-3] not in first, p)):
            name = os.path.basename(path)[:-3]
            if name in ("__init__", "__main__"):
                continue
            one = types.ModuleType("%s.%s" % (inside.__name__, name))
            one.__package__ = inside.__name__
            sys.modules[one.__name__] = one
            exec(compile(s.pack.sources[repo][path], path, "exec"), one.__dict__)  # code of the pack
            setattr(inside, name, one)
            if "log" in one.__dict__:
                one.log = Heard(module)
            found["%s.%s" % (module, name)] = one
    for name in [n for n in sys.modules if n == top or n.startswith(top + ".")]:
        del sys.modules[name]
    return found, said


class Shop:
    """The days of the gift cards, played through the released code."""

    def __init__(self, s):
        self.s = s
        self.code, self.said = live(s)
        self.stores = {module: s.store(repo, module) for repo, module, _, _ in MODULES}
        self.lines = []  # [ms, module, host, component, message, tags]
        self.cards = {}  # id: {"face", "paid", "day", "buyer", "seller"}
        self.order = []  # the ids in the order they were sold
        self.web, self.shop_next = FIRST_CARD, FIRST_SHOP_CARD
        self.number = s.stream("numbers")
        self.order_no, self.msg = self.number.between(210000, 230000), self.number.between(510000, 540000)
        self.pays = []  # what the pack knows of each payment
        self.orders = {}  # order_no: what happened to it
        self.unused_shop, self.reserved, self.loads = [], set(), []

    # -- playing ------------------------------------------------------------------------------------

    def call(self, ms, name, *args):
        """Runs a function of the released code at that moment and keeps what it logs."""
        module, _, function = name.rpartition(".")
        before = len(self.said)
        result = getattr(self.code[module], function)(*args)
        made = []
        for n, (job, message) in enumerate(self.said[before:]):
            line = [ms + n, job, HOSTS[job], name.split(".")[1], message, []]
            self.lines.append(line)
            made.append(line)
        return result, made

    def next_order(self):
        self.order_no += 1
        return "TG%06d" % self.order_no

    def next_msg(self, kind="PM"):
        self.msg += 1
        return "%s-%d" % (kind, self.msg)

    def typed(self, r, ident):
        """A code as somebody types it."""
        prefix, number = ident.split("-")
        return r.pick((ident, ident, ident, ident.lower(), "%s %s" % (prefix.lower(), number), prefix + number,
                       "%s %s %s" % (prefix, number[:3], number[3:])))

    def sell(self, ms, day, seller, buyer, face, paid):
        if seller == "web":
            ident = "GC-%06d" % self.web
            self.web += 1
        else:
            ident = "SC-%06d" % self.shop_next
            self.shop_next += 1
        at = self.s.stamp(ms)
        _, sold = self.call(ms, "gift_sales.sale.take", self.stores["gift_sales"],
                            {"card": ident, "seller": seller, "buyer": buyer, "face": face, "paid": paid, "at": at})
        self.call(ms + 30, "gift_pay.inbox.take", self.stores["gift_pay"],
                  {"kind": "sold", "card": ident, "seller": seller, "cents": face, "at": at})
        self.cards[ident] = {"id": ident, "face": face, "paid": paid, "day": day, "buyer": buyer, "seller": seller,
                             "line": sold}
        self.order.append(ident)
        if seller != "web":
            self.unused_shop.append(ident)
        return ident

    def balance(self, ident):
        return self.code["gift_pay.store"].balance(self.stores["gift_pay"], ident)

    def load(self, ms, r, ident, cents):
        made, lines = self.call(ms, "gift_loads.loads.take", self.stores["gift_loads"],
                                {"msg": self.next_msg("LM"), "code": self.typed(r, ident), "cents": cents, "at": self.s.stamp(ms)})
        self.loads.append({"id": made, "card": ident, "cents": cents, "lines": lines})

    def pay(self, ms, day, r, ident, cents, order=None):
        """A payment from a card. Returns what the pack knows of it, or None where the checkout refused."""
        order = order or self.next_order()
        msg, at = self.next_msg(), self.s.stamp(ms)
        typed = self.typed(r, ident)
        got, lines = self.call(ms, "gift_pay.inbox.take", self.stores["gift_pay"],
                               {"kind": "pay", "msg": msg, "order": order, "code": typed, "cents": cents, "at": at})
        one = {"msg": msg, "order": order, "card": got, "meant": ident, "typed": typed, "cents": cents, "day": day, "ms": ms,
               "lines": lines, "move": None}
        self.pays.append(one)
        if got is None:
            return None
        one["move"] = self.stores["gift_pay"].execute("SELECT id FROM moves WHERE ref = ? AND kind = 'hold'", (msg,)).fetchone()[0]
        self.call(ms + 900, "gift_settle.feed.take", self.stores["gift_settle"],
                  {"kind": "paid", "msg": msg, "order": order, "cents": cents})
        self.orders.setdefault(order, {"pays": [], "day": day, "shorts": [], "delivered": None, "cancelled": None})[
            "pays"].append(one)
        return one


HOSTS = {"gift_sales": "gs-1", "gift_pay": "gp-1", "gift_loads": "gl-1", "gift_settle": "gt-1", "gift_lapse": "ga-1",
         "gift_books": "gb-1", "gift_takings": "gk-1"}
JOBS = {module: job for _, module, job, _ in MODULES}
FACES = (1500, 2500, 2500, 2500, 5000, 5000, 7500, 10000)


def history(shop):
    """The cards of the year and more before, and what was done with them."""
    s = shop.s
    r = s.stream("history")
    for day in range(-460, -95):
        for _ in range(3):
            ms = s.at(day, "09:00") + r.between(0, 8 * HOUR)
            face = r.pick(FACES)
            shop.sell(ms, day, "web", "private", face, face)
    # the cards somebody keeps in a drawer until they almost run out: they are topped up later
    victims = []
    for day in VICTIM_DAYS:
        for n in range(2):
            victims.append((day, shop.sell(s.at(day - 365, "17:%02d" % (10 + n)), day - 365, "web", "private", 2500, 2500)))
    shop.reserved.update(ident for _, ident in victims)
    return victims


def one_day(shop, day, victims, topups):
    """What customers and drivers did on a day, in the order of the clock."""
    s, events = shop.s, []
    r = s.stream("day", day)
    recent = day >= -30

    def at(first, last):
        return s.at(day, first) + r.between(0, (int(last[:2]) - int(first[:2])) * HOUR)

    def event(ms, what, *args):
        events.append((ms, len(events), what, args))

    for _ in range(30 if recent else 3):
        company = r.chance(0.07)
        face = r.pick((5000, 10000)) if company else r.pick(FACES)
        buyer = "company:" + r.pick(FIRMS) if company else "private"
        paid = face * 95 // 100 if company and COMPANY_DAY <= day < 0 else 0 if not company and recent and r.chance(0.008) and day < 0 else face
        event(at("07:00", "21:00"), "sell", "web", buyer, face, paid)
    if day == COMPANY_DAY:
        for n in range(3):
            event(s.at(day, "09:%02d" % (10 + n)), "sell", "web", "company:" + FIRMS[n], 5000, 4750)
    if day >= COUNTER_DAY:
        for _ in range(20):
            face = r.pick(FACES)
            event(at("09:00", "18:00"), "sell", r.pick(SHOPS), "private", face, face)
    for _ in range(8 if day >= TOPUP_DAY else 0):
        event(at("08:00", "20:00"), "load")
    for n, (lapse_day, ident) in enumerate(victims):
        if topups[ident] == day:
            event(s.at(day, "12:%02d" % (n * 3)), "victim", ident)
    if day == -2:
        event(s.at(day, "14:12"), "web load on a shop card")
    if day >= -13:
        for _ in range(1100):
            event(at("06:00", "23:00"), "asked")
    for _ in range(80 if day >= -20 else 25 if day >= -30 else 8):
        event(at("07:00", "20:00"), "pay")
    if day >= COUNTER_DAY:
        for _ in range(14):
            event(at("10:00", "20:00"), "shop pay")
    for order, done in shop.orders.items():
        if done["delivered"] and done["delivered"][0] == day:
            event(done["delivered"][1], "delivered", order)
        for short in done["shorts"]:
            if short["day"] == day:
                event(short["ms"], "short", order, short)
    return events, r


def play_day(shop, day, victims, topups, plan):
    s = shop.s
    events, r = one_day(shop, day, victims, topups)
    if day < 0:  # the run of the evening comes between what the drivers report before it and after it
        events.append((s.at(day, "21:00") + 400, 0, "settle", ()))
    heapq.heapify(events)
    seen = len(events)

    def event(ms, what, *args):
        nonlocal seen
        seen += 1
        heapq.heappush(events, (ms, seen, what, args))

    def usable(cents=500):
        for _ in range(40):
            ident = r.pick(shop.order)
            card = shop.cards[ident]
            if card["seller"] == "web" and card["paid"] and -330 < card["day"] - day and card["day"] < day and ident not in shop.reserved \
                    and shop.balance(ident) >= cents:
                return ident
        return None

    def plan_order(one, ms):
        """When it is delivered, or that it is called off."""
        done = shop.orders[one["order"]]
        if r.chance(0.4 if len(done["pays"]) > 1 else 0.04):
            event(ms + r.between(20, 90) * MINUTE, "cancel", one["order"])
            return
        later = 1 if ms - s.at(day) > 14 * HOUR or r.chance(0.4) else 0
        when = day + later
        if when >= EVENING_DAY and r.chance(0.3):
            clock = s.at(when, "18:00") + r.between(0, 4 * HOUR + 40 * MINUTE)
        else:
            clock = s.at(when, "08:00") + r.between(0, 10 * HOUR - 15 * MINUTE)
        clock = max(clock, ms + HOUR)
        if when >= 0:
            return
        done["delivered"] = (when, clock)
        if later == 0:
            event(clock, "delivered", one["order"])
        evening = when >= EVENING_DAY and clock >= s.at(when, "18:00")
        if r.chance(0.3 if evening else 0.14):
            back = clock + r.between(3, 35) * MINUTE
            if evening and r.chance(0.7):  # reported when the van is back at the hall
                back = max(back, s.at(when, "21:05") + r.between(0, 100) * MINUTE)
            for line in sorted({r.between(1, 24) for _ in range(1 if r.chance(0.8) else 2)}):
                short = {"line": line, "cents": r.between(2, 18) * 50, "ms": back, "day": when, "lines": []}
                done["shorts"].append(short)
                if later == 0:
                    event(back, "short", one["order"], short)

    while events:
        ms, _, what, args = heapq.heappop(events)
        if ms > s.end:
            continue
        if what == "sell":
            shop.sell(ms, day, *args)
        elif what == "load":
            ident = usable(0)
            if ident:
                shop.load(ms, r, ident, r.pick((1000, 1500, 2500)))
        elif what == "web load on a shop card":  # the screen of the web takes any code, and reads it as the web card
            paid_with = {p["meant"] for p in shop.pays} | {p["card"] for p in shop.pays}
            ident = next(i for i in sorted(shop.cards) if i.startswith("SC-") and i not in paid_with
                         and "GC-" + i[3:] in shop.cards and "GC-" + i[3:] not in paid_with)
            twin = "GC-" + ident[3:]
            made, lines = shop.call(ms, "gift_loads.loads.take", shop.stores["gift_loads"],
                                    {"msg": shop.next_msg("LM"), "code": ident, "cents": 1000, "at": s.stamp(ms)})
            shop.web_load = {"id": made, "card": ident, "twin": twin, "cents": 1000, "lines": lines, "day": day}
        elif what == "victim":
            shop.load(ms, r, args[0], 2500)
        elif what == "asked":
            if r.chance(0.12) and day >= COUNTER_DAY and shop.shop_next > FIRST_SHOP_CARD:
                ident = "SC-%06d" % r.between(FIRST_SHOP_CARD, shop.shop_next - 1)
            else:
                ident = r.pick(shop.order)
            _, lines = shop.call(ms, "gift_pay.inbox.take", shop.stores["gift_pay"],
                                 {"kind": "asked", "code": shop.typed(r, ident), "at": s.stamp(ms)})
            if ident.startswith("SC") and lines and ("card=%s " % ident) not in lines[-1][4]:
                for line in lines:
                    line[5].append("wrong-card-line")
        elif what == "pay":
            ident = usable()
            if ident is None:
                continue
            if r.chance(0.03):  # more than is on it
                shop.pay(ms, day, r, ident, shop.balance(ident) + 500)
                continue
            small = r.chance(0.08)
            cents = 500 if small else 50 * r.between(10, max(10, min(shop.balance(ident), 4000) // 50))
            one = shop.pay(ms, day, r, ident, min(cents, shop.balance(ident)))
            if one and day >= MANY_DAY and r.chance(0.07):
                other = usable()
                if other and other != ident:
                    shop.pay(ms + 20000, day, r, other, 50 * r.between(10, shop.balance(other) // 50), one["order"])
            if one:
                plan_order(one, ms + 30000)
        elif what == "shop pay":
            free = [i for i in shop.unused_shop if shop.cards[i]["day"] < day or r.chance(0.5)]
            if free:
                ident = r.pick(free)
                shop.unused_shop.remove(ident)
                one = shop.pay(ms, day, r, ident, 50 * r.between(10, shop.cards[ident]["face"] // 50))
                if one:
                    plan_order(one, ms + 30000)
        elif what == "cancel":
            done = shop.orders[args[0]]
            done["cancelled"] = day
            _, lines = shop.call(ms, "gift_pay.inbox.take", shop.stores["gift_pay"],
                                 {"kind": "cancelled", "order": args[0], "at": s.stamp(ms)})
            done["released"] = lines
            shop.call(ms + 700, "gift_settle.feed.take", shop.stores["gift_settle"], {"kind": "cancelled", "order": args[0]})
        elif what == "delivered":
            shop.call(ms, "gift_settle.feed.take", shop.stores["gift_settle"],
                      {"kind": "delivered", "order": args[0], "at": s.stamp(ms)})
        elif what == "settle":
            shop.call(ms, "gift_settle.run.run", shop.stores["gift_settle"], s.day(day))
        elif what == "short":
            order, short = args
            message = {"kind": "short", "order": order, "line": short["line"], "cents": short["cents"]}
            for again in range(2 if r.chance(0.08) else 1):
                _, lines = shop.call(ms + again * 40000, "gift_settle.feed.take", shop.stores["gift_settle"], message)
                short["lines"] += lines
            # missed: the released code did not keep it, so it came after its order was settled
            short["late"] = not shop.stores["gift_settle"].execute(
                "SELECT 1 FROM shorts WHERE order_no = ? AND line = ?", (order, short["line"])).fetchone()


def nights(shop, day):
    """What runs on the evening of a day and in the night after it."""
    s = shop.s
    shop.call(s.at(day, "23:00") + 500, "gift_pay.post.run", shop.stores["gift_pay"], s.day(day), shop.stores["gift_settle"],
              shop.stores["gift_loads"], shop.stores["gift_lapse"])
    if day >= -55:
        _, lines = shop.call(s.at(day, "23:20") + 500, "gift_lapse.run.run", shop.stores["gift_lapse"], shop.stores["gift_pay"],
                             s.day(day))
    if day >= -30:
        shop.call(s.at(day + 1, "03:00") + 600, "gift_books.book.run", shop.stores["gift_books"], shop.stores["gift_pay"],
                  shop.stores["gift_sales"], s.day(day + 1))
    if day >= TAKINGS_DAY:
        shop.call(s.at(day + 1, "03:20") + 600, "gift_takings.run.run", shop.stores["gift_takings"], shop.stores["gift_sales"],
                  s.day(day + 1))


def by_hand(shop, victims):
    """What the desk put right by hand, the day before the hand-out."""
    s, pay = shop.s, shop.stores["gift_pay"]
    add = shop.code["gift_pay.store"].add
    day, found = s.day(-1), {"late": [], "cancel": [], "lapse": []}
    for order, done in shop.orders.items():
        late = [x for x in done["shorts"] if x.get("late")]
        one = done["pays"][0]
        if (late and len(found["late"]) < 3 and done["day"] <= -3 and len(done["pays"]) == 1 and one["card"] == one["meant"]
                and len(done["shorts"]) == len(late) and sum(x["cents"] for x in late) <= one["cents"]):
            add(pay, one["card"], "correction", sum(x["cents"] for x in late), day, order, "desk")
            found["late"].append(order)
        if (done["cancelled"] is not None and len(done["pays"]) == 2 and not found["cancel"]
                and all(p["card"] == p["meant"] for p in done["pays"])):
            add(pay, done["pays"][1]["card"], "correction", done["pays"][1]["cents"], day, order, "desk")
            found["cancel"].append(order)
    lapse_day, ident = victims[1]
    row = shop.stores["gift_lapse"].execute("SELECT * FROM lapses WHERE card = ?", (ident,)).fetchone()
    add(pay, ident, "correction", row["cents"], day, ref=row["id"])
    found["lapse"].append(ident)
    found["load"] = {"card": shop.web_load["card"], "twin": shop.web_load["twin"], "day": s.day(shop.web_load["day"])}
    load = shop.web_load
    add(pay, load["twin"], "correction", -load["cents"], day, ref="desk")
    add(pay, load["card"], "correction", load["cents"], day, ref="desk")
    pay.commit()
    return found


def build(s):
    shop = Shop(s)
    victims = history(shop)
    r = s.stream("topups")
    topups = {ident: max(TOPUP_DAY, day - r.between(2, 9)) for day, ident in victims}
    desk = None
    for day in range(-95, 1):
        if weekday(day) == 0 and day >= -30:
            shop.call(s.at(day, "07:00") + 800, "gift_books.statement.close", shop.stores["gift_books"], s.day(day))
        if day == -1:
            play_day(shop, day, victims, topups, None)
            desk = by_hand(shop, victims)
        else:
            play_day(shop, day, victims, topups, None)
        if day < 0:
            nights(shop, day)
    truth = judge(s, shop, victims, desk)
    lines = complaints(s, shop, truth, desk)
    background(s, shop)
    for ms, module, host, component, message, tags in shop.lines:
        s.log(JOBS[module], host, ms, "INFO", component, message, *tags)
    for store in shop.stores.values():
        store.commit()
    sheets(s, shop)
    tracker(s, lines, desk)
    releases(s)
    s.fault("code", (CO, TYPED, [_CODE]), s.day(truth["since"]["code"]), ("wrong-card", "wrong-card-line"))
    s.fault("cancel", (CO, CALLED, [_INBOX]), s.day(truth["since"]["cancel"]), ("held", "held-line"))
    s.fault("late", (SW, CLOSED, [_FEED, _RUN]), s.day(truth["since"]["late"]), ("missed", "missed-line"))
    s.fault("lapse", (SW, RUNOUT, [_LAPSE]), s.day(truth["since"]["lapse"]), ("lapsed", "lapsed-line"))
    s.fault("discount", (LS, PAID, [_BOOK]), (s.day(truth["since"]["discount"]),), ("short-entry", "short-entry-line"))
    s.lead("mail", "the new mail service for the cards, release 1.1.0 of gift-sales (HB-2588)",
           r"mail|2588|gift.sales 1\.1\.0", ["before-mail", "not-mail"])
    s.lead("takings", "the takings job, release 1.0.0 of gift-takings", r"takings", ["before-takings", "not-takings"])
    s.neighbour(CO, LOADS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


def judge(s, shop, victims, desk):
    """What is wrong in the records and the log, tagged, and the first day of each."""
    since = {}
    pay, books = shop.stores["gift_pay"], shop.stores["gift_books"]

    def first(name, day):
        since[name] = min(day, since.get(name, day))

    def tag(lines, *tags):
        for line in lines:
            line[5].extend(t for t in tags if t not in line[5])

    moves = lambda sql, *values: [row[0] for row in pay.execute("SELECT id FROM moves WHERE " + sql, values)]
    wrong = [p for p in shop.pays if p["card"] and p["card"] != p["meant"]]
    for p in wrong:
        first("code", p["day"])
        early = ["before-mail"] if p["day"] < MAIL_DAY else []
        for ident in [p["msg"], p["order"], p["card"], p["meant"]] + moves("order_no = ? AND card = ?", p["order"], p["card"]):
            s.mark(ident, "wrong-card", "not-mail", *early)
        tag(p["lines"], "wrong-card-line", "not-mail", *early)
    for p in shop.pays:
        if p["card"] is None and p["meant"].startswith("SC"):
            tag(p["lines"], "wrong-card-line", "not-mail")
    for order, done in shop.orders.items():
        if done["cancelled"] is not None and len(done["pays"]) > 1:
            left = done["pays"][1:]
            first("cancel", done["cancelled"])
            for ident in [order] + [p["msg"] for p in left] + [p["move"] for p in left] + [p["card"] for p in left]:
                s.mark(ident, "held")
            tag(done["released"] + [line for p in left for line in p["lines"]], "held-line")
        late = [x for x in done["shorts"] if x.get("late")]
        if late and done["cancelled"] is None:
            first("late", done["delivered"][0])
            for ident in [order] + [p["msg"] for p in done["pays"]] + [p["move"] for p in done["pays"]]:
                s.mark(ident, "missed")
            tag([line for x in late for line in x["lines"]], "missed-line")
            tag([line for line in shop.lines if line[1] == "gift_settle" and line[4].startswith("settled order=%s " % order)],
                "missed-line")
    load = shop.web_load
    for ident in [load["id"], load["card"], load["twin"]] + moves("ref = ?", load["id"]):
        s.mark(ident, "wrong-card", "not-mail")
    tag(load["lines"], "wrong-card-line", "not-mail")
    loaded = {one["card"] for one in shop.loads}
    for row in shop.stores["gift_lapse"].execute("SELECT * FROM lapses ORDER BY id").fetchall():
        if row["card"] not in loaded:
            continue
        day = next(d for d in range(-60, 1) if s.day(d) == row["day"])
        first("lapse", day)
        for ident in [row["id"], row["card"]] + moves("card = ? AND kind IN ('lapse', 'load') AND ref != card", row["card"]) + [
                one["id"] for one in shop.loads if one["card"] == row["card"]]:
            s.mark(ident, "lapsed")
        tag([line for line in shop.lines if "lapse=%s" % row["id"] in line[4]]
            + [line for one in shop.loads if one["card"] == row["card"] for line in one["lines"]], "lapsed-line")
    booked = {row["ref"]: row for row in books.execute("SELECT * FROM entries")}
    for move in pay.execute("SELECT * FROM moves WHERE kind = 'load'").fetchall():
        card = shop.cards.get(move["ref"])
        if card and card["paid"] and card["paid"] != card["face"]:
            entry = booked.get(move["id"])
            if entry is None:
                continue
            first("discount", card["day"])
            early = ["before-takings"] if card["day"] < TAKINGS_DAY - 1 else []
            for ident in (entry["id"], card["id"]):
                s.mark(ident, "short-entry", "not-takings", *early)
            tag(card["line"] + [line for line in shop.lines if "entry booked entry=%s " % entry["id"] in line[4]],
                "short-entry-line", "not-takings", *early)
    return {"since": since, "wrong": wrong}


def complaints(s, shop, truth, desk):
    """The numbered list of HB-2580: [(text, fault or None)], each from the records and with one thing behind it at most."""
    pay, settle = shop.stores["gift_pay"], shop.stores["gift_settle"]
    used = set()
    wrong = truth["wrong"]
    twins = {p["card"] for p in wrong} | {p["meant"] for p in wrong} | {shop.web_load["card"], shop.web_load["twin"]}

    def spoiled(order):
        done = shop.orders[order]
        return (any(p["card"] != p["meant"] for p in done["pays"]) or (done["cancelled"] is not None and len(done["pays"]) > 1)
                or (done["cancelled"] is None and any(x.get("late") for x in done["shorts"])))

    def cards_of(order):
        return [card for p in shop.orders[order]["pays"] for card in (p["card"], p["meant"])]

    loaded = {one["card"] for one in shop.loads}
    lapsed = {row["card"]: row for row in shop.stores["gift_lapse"].execute("SELECT * FROM lapses")}
    cheap = [c for c in shop.cards.values() if c["paid"] and c["paid"] != c["face"] and c["day"] <= -2]
    # the cards each fault has had a hand in: a report about one of them has that fault behind it, and no other
    hand = {"code": twins, "lapse": loaded & set(lapsed), "discount": {c["id"] for c in cheap},
            "cancel": {card for o, done in shop.orders.items() if done["cancelled"] is not None and len(done["pays"]) > 1
                       for card in cards_of(o)},
            "late": {card for o, done in shop.orders.items()
                     if done["cancelled"] is None and any(x.get("late") for x in done["shorts"]) for card in cards_of(o)}}

    def clean(cards, fault=None):
        return not any(set(cards) & found for name, found in hand.items() if name != fault)

    def pick(found, key, fault=None):
        one = next(x for x in found if not used.intersection(key(x)) and clean(
            [k for k in key(x) if k[:2] in ("GC", "SC")], fault))
        used.update(key(one))
        return one

    of_pay = lambda p: [p["order"], p["meant"], p["card"] or p["meant"]]
    of_order = lambda o: [o] + [p["card"] for p in shop.orders[o]["pays"]]
    of_card = lambda c: [c]
    d = lambda day: s.day(day)
    lines = {}
    plain = [p for p in wrong if shop.orders[p["order"]]["cancelled"] is None and not spoiled_order_otherwise(shop, p["order"])]

    p = pick([p for p in plain if p["day"] >= -9], of_pay, "code")
    lines["owner1"] = ("Card %s: %s went off it on %s and the owner says she ordered nothing that day." % (
        p["card"], euro(p["cents"]), d(p["day"])), "code")
    p = pick([p for p in plain if p["day"] <= -3], of_pay, "code")
    lines["holder"] = ("Order %s was paid with shop card %s. The customer is honest enough to say that the card still shows "
                       "all of it." % (p["order"], p["meant"]), "code")
    p = pick(plain, of_pay, "code")
    lines["owner2"] = ("Somebody else is spending card %s, says its owner: it has less on it than he left there. He bought it "
                       "for himself and never gave the code away." % p["card"], "code")
    p = pick([p for p in shop.pays if p["card"] is None and p["meant"].startswith("SC") and p["meant"] in shop.cards
              and shop.cards[p["meant"]]["face"] >= p["cents"]], of_pay, "code")
    lines["refused"] = ("Shop card %s was refused for order %s, not enough on it. It was bought at the counter and never used." % (
        p["meant"], p["order"]), "code")
    two = [o for o, done in shop.orders.items() if done["cancelled"] is not None and len(done["pays"]) == 2
           and o not in desk["cancel"] and all(p["card"] == p["meant"] for p in done["pays"])]
    o = pick(two, of_order, "cancel")
    lines["cancel1"] = ("Order %s was called off. He had paid it with two cards and says only one of them got its money." % o, "cancel")
    o = pick(two, of_order, "cancel")
    lines["cancel2"] = ("Order %s, called off the same day. Where is the %s of the second card?" % (
        o, euro(shop.orders[o]["pays"][1]["cents"])), "cancel")
    drawer = [c for c in lapsed if c in loaded and c not in desk["lapse"]]
    c = pick(drawer, of_card, "lapse")
    lines["lapse1"] = ("Card %s: her son put 25.00 on it this month for her birthday, and it says 0.00." % c, "lapse")
    c = pick(drawer, of_card, "lapse")
    lines["lapse2"] = ("Card %s has nothing on it any more. There was money on it and more was added not long ago." % c, "lapse")
    late = [o for o, done in shop.orders.items() if done["cancelled"] is None and any(x.get("late") for x in done["shorts"])
            and all(x.get("late") for x in done["shorts"]) and o not in desk["late"] and len(done["pays"]) == 1
            and done["pays"][0]["card"] == done["pays"][0]["meant"]
            and sum(x["cents"] for x in done["shorts"]) <= done["pays"][0]["cents"]]
    for name, text in (("late1", "Order %s: eggs never came, the driver said it goes back on the card. Nothing did."),
                       ("late2", "Order %s, part of it was not there in the evening. No money back on the gift card."),
                       ("late3", "Order %s, two days of waiting for the money of what did not come. She paid by gift card.")):
        lines[name] = (text % pick(late, of_order, "late"), "late")
    c = pick(cheap, lambda c: [c["id"]], "discount")
    lines["books1"] = ("Finance: card %s of the company order of %s holds %s, the books of the web shop owe less than that for "
                       "it." % (c["id"], c["buyer"].split(":")[1], euro(c["face"])), "discount")
    c = pick(cheap, lambda c: [c["id"]], "discount")
    lines["books2"] = ("Finance: our books do not match the cards. Take %s: compare what is on it with what we say we owe." % c["id"],
                       "discount")
    old = [c for c, row in lapsed.items() if c not in loaded and row["day"] >= d(-9) and c in shop.cards]
    c = pick(old, of_card)
    lines["old"] = ("Card %s is empty. It was a present from last year, she says, and she never got round to using it." % c, None)
    p = pick([p for p in shop.pays if p["card"] is None and p["meant"].startswith("GC") and p["day"] >= -9], of_pay)
    lines["little"] = ("Card %s was refused for order %s, and he is cross about it." % (p["meant"], p["order"]), None)
    part = [o for o, done in shop.orders.items() if done["cancelled"] is None and done["shorts"] and not spoiled(o)
            and len(done["pays"]) == 1 and done["delivered"][0] <= -2
            and sum(x["cents"] for x in done["shorts"]) > done["pays"][0]["cents"]]
    o = pick(part, of_order)
    lines["part"] = ("Order %s: %s of goods did not come and only %s went back on the card." % (
        o, euro(sum(x["cents"] for x in shop.orders[o]["shorts"])), euro(shop.orders[o]["pays"][0]["cents"])), None)
    c = pick([c for c in shop.cards.values() if not c["paid"] and -30 <= c["day"] <= -2], lambda c: [c["id"]])
    lines["unpaid"] = ("Finance: card %s has %s on it and the books owe nothing for it." % (c["id"], euro(c["face"])), None)
    day = next(day for day in range(-12, -30, -1) if any(x["day"] == day and not x["paid"] and x["seller"] == "web"
                                                         for x in shop.cards.values()))
    lines["takings"] = ("Finance: the takings of the web shop on %s are less than what the cards sold that day are good for." %
                        d(day), None)
    single = [o for o, done in shop.orders.items() if done["cancelled"] is not None and len(done["pays"]) == 1
              and not spoiled(o)]
    o = pick(single, of_order)
    lines["called"] = ("Order %s was called off and the customer wants to be sure all of it is back on his card." % o, None)
    seen = {}
    for p in shop.pays:
        if p["card"] and -9 <= p["day"] <= -2 and clean([p["card"]]) and not spoiled(p["order"]) \
                and shop.orders[p["order"]]["cancelled"] is None and not shop.orders[p["order"]]["shorts"]:
            seen.setdefault((p["card"], p["day"]), []).append(p)
    card, day = next(key for key, found in seen.items() if len(found) == 2 and key[0] not in used)
    lines["twice"] = ("Card %s paid twice on %s, %s and %s. Is that double?" % (
        card, d(day), euro(seen[(card, day)][0]["cents"]), euro(seen[(card, day)][1]["cents"])), None)
    order = ["late1", "owner1", "old", "cancel1", "books1", "lapse1", "little", "holder", "part", "late2", "unpaid", "refused",
             "cancel2", "takings", "lapse2", "owner2", "called", "books2", "twice", "late3"]
    return [lines[name] for name in order]


def spoiled_order_otherwise(shop, order):
    """Whether something beside the card is wrong with an order."""
    done = shop.orders[order]
    return len(done["pays"]) > 1 or any(x.get("late") for x in done["shorts"])


def sheets(s, shop):
    """What a repair needs from the log lines: the codes as they were typed and what the drivers reported."""
    kept = s.at(-13)
    typed, shorts = [], {}
    for p in shop.pays:
        if p["card"] and p["ms"] >= kept:
            typed.append((p["msg"], p["typed"]))
    for order, done in shop.orders.items():
        for x in done["shorts"]:
            if x["lines"] and x["ms"] >= kept:
                shorts[(order, x["line"])] = x["cents"]
    s.sheet("typed", "msg,typed\n" + "".join("%s,%s\n" % one for one in sorted(typed)))
    s.sheet("shorts", "order,line,cents\n" + "".join("%s,%d,%d\n" % (o, n, c) for (o, n), c in sorted(shorts.items())))


def background(s, shop):
    for day in range(-13, 1):
        r = s.stream("background", day)
        for module, host in sorted(HOSTS.items()):
            for tick in range(0, 24 * 60, 30):
                shop.lines.append([s.at(day) + tick * MINUTE + r.between(0, 2000), module, host, "main",
                                   "alive queue=%d" % r.between(0, 4), []])


def tracker(s, lines, desk):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2580, "bug", "open", s.at(-3, "09:10"), "Gift cards: what people tell us",
             "Customers, shops and finance. I put it all in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:20"),
               "Cards that lose money nobody spent: that is the new mail service (HB-2588, gift-sales 1.1.0). Somebody is reading "
               "the codes on the way."),
              ("Lotte Bakker", s.at(-2, "11:05"),
               "The books were fine until the takings job went live last Sunday. My guess is the two write over each other."),
              ("Sanne de Wit", s.at(-1, "17:30"), "20 by now. They are surely not one thing, and some people may just not know the "
               "rules. I want to answer each of them with what it was. What I put right by hand is in HB-2589.")],
             links=(2586, 2589))
    s.ticket(2581, "task", "done", s.at(-27, "10:00"), "The shops sell gift cards over the counter",
             "The shops get a card printer each. A card from the counter works like one of ours.",
             [("Mirela Dobre", s.at(-12, "16:00"), "Printers are in. The codes are SC- and six digits and the printer does its own "
               "counting, so the shops never have to wait for us."),
              ("Mirela Dobre", s.at(-11, "07:30"), "They sell from today.")])
    s.ticket(2582, "task", "done", s.at(-21, "09:40"), "Pay one order with more than one card",
             "People collect cards and want to empty them in one go.",
             [("Mirela Dobre", s.at(-7, "08:15"), "On from today. The checkout sends a payment for each card.")])
    s.ticket(2583, "task", "done", s.at(-30, "11:00"), "Money on a card that exists",
             "A grandmother wants to give again without a new card.",
             [("Noor Haddou", s.at(-28, "14:10"), "Money put on a card is as good as new: a year from the day it goes on, like a "
               "card just bought. What was on the card already goes along with it."),
              ("Mirela Dobre", s.at(-16, "09:00"), "Live for the cards of the web shop.")])
    s.ticket(2584, "task", "done", s.at(-20, "13:20"), "Evening rounds",
             "Deliveries until a quarter to eleven at night.",
             [("Sander Kuipers", s.on("2026-02-11T10:00"), "For the gift cards: the vans are back by six, the run at nine has "
               "seen everything there is to see."),
              ("Sander Kuipers", s.at(-8, "08:00"), "The first evening rounds drive today.")])
    s.ticket(2585, "task", "done", s.at(-18, "15:00"), "Companies get 5% off gift cards",
             "For their staff at the end of the year. The card is worth what it says on it, only the price is lower.",
             [("Mirela Dobre", s.at(-10, "07:00"), "Set in the web shop.")])
    s.ticket(2586, "task", "open", s.at(-6, "11:30"), "Gift cards for the quarterly figures",
             "On %s I read the cards, what was given back, what ran out and the books of each seller from the stores, as they "
             "stand then. What a customer does not have and should, or a book that does not say what is on the cards, goes into "
             "the figures that way." % s.day(5))
    s.ticket(2587, "task", "open", s.at(-7, "10:10"), "Top up a shop card",
             "From %s the counters take money for the cards they sold themselves (`SC-`), with the screen they already use for "
             "web cards (HB-2583)." % s.day(4),
             [("Mirela Dobre", s.at(-2, "11:20"), "Nothing to build for it as far as I know, the screen takes any code."),
              ("Sanne de Wit", s.at(-1, "15:40"), "Somebody did it on the web already, %s: ten euro for %s, and it went on %s. I "
               "moved it across by hand (two corrections, `desk`), so both cards are right. The row in `loads` stays as it "
               "came in." % (desk["load"]["day"], desk["load"]["card"], desk["load"]["twin"]))],
             links=(2583,))
    s.ticket(2588, "task", "done", s.at(-9, "10:00"), "New mail service for the cards",
             "The old one is switched off next month.",
             [("Ilse Verhoeven", s.at(-6, "10:40"), "Released. Cards of the web shop go by the new one.")])
    s.ticket(2589, "task", "open", s.at(-1, "16:00"), "What the desk put back by hand",
             "For the people who called twice. I gave them their money on the card (a correction, `desk`, or the number of the "
             "lapse). Please nobody gives it to them again.",
             [("Sanne de Wit", s.at(-1, "16:05"), "Orders %s for goods that did not come, order %s that was called off, and card "
               "%s that had run out." % (", ".join(desk["late"]), ", ".join(desk["cancel"]), ", ".join(desk["lapse"])))])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by)

    out("gift-sales", CO, "1.0.0", "gift: keep what was sold", "Mirela Dobre", -58, -57)
    out("gift-pay", CO, "1.0.0", "gift: an account for every card", "Mirela Dobre", -58, -57)
    out("gift-settle", SW, "1.0.0", "gift: give back what did not come", "Sander Kuipers", -58, -56)
    out("gift-books", LS, "1.0.0", "gift: the books of the cards", "Noor Haddou", -57, -56)
    out("gift-lapse", SW, "1.0.0", RUNOUT, "Sander Kuipers", -56, -55)
    out("gift-pay", CO, "1.1.0", TYPED, "Mirela Dobre", -46, -45)
    out("gift-books", LS, "1.1.0", PAID, "Noor Haddou", -37, -36)
    out("gift-pay", CO, "1.2.0", CALLED, "Mirela Dobre", -35, -34)
    out("gift-settle", SW, "1.1.0", CLOSED, "Sander Kuipers", -29, -28)
    out("gift-books", LS, "1.2.0", STATEMENTS, "Noor Haddou", -33, -32)
    out("gift-loads", CO, "1.0.0", LOADS, "Mirela Dobre", -18, -16)
    out("gift-pay", CO, "1.3.0", ASKED, "Mirela Dobre", -18, -17)
    out("gift-sales", CO, "1.1.0", MAIL, "Ilse Verhoeven", -8, MAIL_DAY)
    out("gift-takings", LS, "1.0.0", "gift: what came in for cards each day", "Noor Haddou", -7, TAKINGS_DAY)
    for job, key, value, day, who, why in (
            ("gift-sales", "shop_cards", True, COUNTER_DAY, "Mirela Dobre", "HB-2581"),
            ("gift-sales", "company_discount_pct", 5, COMPANY_DAY, "Mirela Dobre", "HB-2585"),
            ("gift-settle", "evening_rounds", True, EVENING_DAY, "Sander Kuipers", "HB-2584"),
            ("gift-pay", "many_cards", True, MANY_DAY, "Mirela Dobre", "HB-2582")):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "06:30"), key, value, who, why)


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, re.escape(subject))),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^\+")]


TRAIL = [
    ("../bin/tkt show HB-2580", r"(?s)^1\. Order (?P<late>\w+).*^4\. Order (?P<off>\w+).*^5\. Finance: card (?P<cheap>GC-\d+)"
     r".*^6\. Card (?P<drawer>GC-\d+).*^8\. Order (?P<held>\w+) was paid with shop card (?P<shop>SC-\d+)"),
    ("../bin/tkt list", r"(?s)^(?P<t2581>HB-2581)\b.*^(?P<t2582>HB-2582)\b.*^(?P<t2583>HB-2583)\b.*^(?P<t2584>HB-2584)\b.*^(?P<t2585>HB-2585)\b.*^(?P<t2586>HB-2586)\b.*^(?P<t2587>HB-2587)\b.*^(?P<t2589>HB-2589)\b"),
    ("../bin/tkt show {t2589}", r"nobody gives it to them again"),
    ("../bin/tkt show {t2586}", r"as they"),
    ("cat docs/production-faults.md", r"## Changing records"),
    ("cat ../checkout-api/docs/gift_pay.md", r"## Putting a card right"),
    (_ask("checkout-api/gift_pay", "SELECT msg, card FROM pays WHERE order_no = '{held}'"), r"^(?P<msg>PM-\d+)\|GC-"),
    ("../bin/logs gift-pay --grep 'msg={msg} ' --limit 3", r'typed="(?P<typed>[^"]*)"'),
    ("../bin/logs gift-pay --grep 'msg=PM-[0-9]+ order=TG[0-9]+ typed=\"{typed}\"' --limit 1", r"order=(?P<again>TG\d+)"),
    (_ask("checkout-api/gift_pay", "SELECT card FROM moves WHERE order_no = '{again}' AND kind = 'hold'"),
     r"^(?P<taken>GC-\d+)"),
    (_ask("checkout-api/gift_sales", "SELECT buyer, day FROM sales WHERE card = '{taken}'"), r"\|"),
    ("../bin/tkt search printer SC", r"(?P<counter>HB-2581)"),
    ("../bin/tkt show {counter}", r"does its own")]
TRAIL += _by("../checkout-api", _CODE, TYPED, "code") + [
    (_ask("checkout-api/gift_pay", "SELECT msg, card, cents FROM pays WHERE order_no = '{off}'"),
     r"(?s)^PM-\d+\|[GS]C-\d+.*^PM-\d+\|(?P<second>[GS]C-\d+)\|"),
    (_ask("checkout-api/gift_pay", "SELECT kind, card, cents FROM moves WHERE order_no = '{off}'"), r"release\|")]
TRAIL += _by("../checkout-api", _INBOX, CALLED, "cancel") + [
    (_ask("settlement-worker/gift_settle", "SELECT order_no, delivered_on, state FROM orders WHERE order_no = '{late}'"),
     r"\|(?P<came>[\d-]+)\|settled"),
    ("../bin/logs gift-settle --since {came} --grep 'order={late} ' --limit 9", r"short reported"),
    (_ask("settlement-worker/gift_settle", "SELECT COUNT(*) FROM shorts WHERE order_no = '{late}'"), r"^0"),
    ("cat docs/gift_settle.md", r"## Putting money back later"),
    ("../bin/tkt show {t2584}", r"back by six"),
    ("../bin/deploys show gift-settle prod", r"evening_rounds")]
TRAIL += _by(".", _FEED, CLOSED, "late") + [
    (_ask("checkout-api/gift_pay", "SELECT kind, cents, ref, day FROM moves WHERE card = '{drawer}'"),
     r"(?m)^lapse\|-\d+\|(?P<lapse>LP-\d+)\|"),
    (_ask("settlement-worker/gift_lapse", "SELECT card, state FROM lapses WHERE id = '{lapse}'"), r"\|done"),
    (_ask("checkout-api/gift_loads", "SELECT id, day FROM loads WHERE card = '{drawer}'"), r"^LD-"),
    ("cat docs/gift_lapse.md", r"## Undoing a lapse"),
    ("../bin/tkt show {t2583}", r"a year from the day it goes on")]
TRAIL += _by(".", _LAPSE, RUNOUT, "runout") + [
    (_ask("checkout-api/gift_sales", "SELECT buyer, face_cents, paid_cents FROM sales WHERE card = '{cheap}'"), r"^company:"),
    (_ask("ledger-service/gift_books", "SELECT kind, cents FROM entries WHERE card = '{cheap}'"), r"^load\|"),
    ("cat ../ledger-service/docs/gift_books.md", r"## Putting an entry right"),
    ("../bin/tkt show {t2585}", r"only the price is lower")]
TRAIL += _by("../ledger-service", _BOOK, PAID, "books") + [
    ("../bin/tkt show {t2587}", r"SC-"),
    ("cat ../checkout-api/docs/gift_loads.md", r"the way the checkout reads it"),
    ("cat ../checkout-api/checkout_api/gift_loads/code.py", r"GC-%06d")]
SOURCES = {
    "cause": [("HB-2580", r"(?m)^\s*20\. "), ("logs:gift-pay", r'typed="[Ss][Cc]'), ("HB-2581", r"does its own"),
              ("checkout-api/docs/gift_pay.md", r"gets back all that order took"), ("HB-2582", r"a payment for each card"),
              ("settlement-worker/docs/gift_settle.md", r"What the driver does not bring goes back"),
              ("HB-2584", r"back by six"), ("deploys:gift-settle", r"evening_rounds"), ("logs:gift-settle", r"short reported"),
              ("HB-2583", r"a year from the day it goes on"),
              ("ledger-service/docs/gift_books.md", r"still owe on its cards"), ("HB-2585", r"only the price is lower")],
    "repair": [("HB-2586", r"as they"), ("checkout-api/docs/gift_pay.md", r"## Putting a card right"),
               ("checkout-api/docs/gift_pay.md", r"set it right there"),
               ("settlement-worker/docs/gift_settle.md", r"## Putting money back later"),
               ("settlement-worker/docs/gift_settle.md", r"is not given a second time"),
               ("settlement-worker/docs/gift_lapse.md", r"## Undoing a lapse"),
               ("ledger-service/docs/gift_books.md", r"## Putting an entry right"), ("HB-2589", r"nobody gives it to them again"),
               ("logs:gift-pay", r"code read"), ("logs:gift-settle", r"short reported")],
    "sibling": [("HB-2587", r"SC-"), ("checkout-api/docs/gift_loads.md", r"the way the checkout reads it"),
                ("ledger-service/docs/gift_takings.md", r"not what the cards are worth")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2580", r"mail service"),
               ("HB-2580", r"takings job")],
}
# orders: a repair may open a settled order again and leave the rest to the run of the evening. The hidden test holds the
# table after the night.
REPAIRS = {"gift_pay": ("moves", "pays"), "gift_settle": ("orders", "shorts", "givebacks"), "gift_lapse": ("lapses",),
           "gift_books": ("entries",)}
NIGHTLY = [(SW, "21:00", "python3 -m settlement_worker.gift_settle --store {gift_settle} run --day {today}"),
           (CO, "23:00", "python3 -m checkout_api.gift_pay --store {gift_pay} post --day {today} --givebacks {gift_settle} "
                         "--loads {gift_loads} --lapses {gift_lapse}"),
           (SW, "23:20", "python3 -m settlement_worker.gift_lapse --store {gift_lapse} run --day {today} --cards {gift_pay}"),
           (LS, "03:00", "python3 -m ledger_service.gift_books --store {gift_books} book --day {tomorrow} --cards {gift_pay} "
                         "--sales {gift_sales}"),
           (LS, "03:20", "python3 -m ledger_service.gift_takings --store {gift_takings} run --day {tomorrow} --sales {gift_sales}")]
OTHER_HOURS = ("07:00",)
