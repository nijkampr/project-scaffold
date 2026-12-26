"""Five faults behind one list of complaints about deals. Since day -10 customers add to an order until five in the
morning, and the checkout prices the whole order with the deals of that moment and not of the day it was placed; and the
books of the shops put every message on the account, although each one has all that the order has off. Since day -8 the
app asks for a code again when it hears nothing, and the second answer is that the code is spent, also for the order that
spent it. Since day -9 there are three-for-two deals, and what did not come is paid back as a share of the line, which was
right for a percentage off. Since day -7 a full hall sends orders to the other one, and the claim on the supplier goes
under the hall of the shop; which hall packed an order is only in the log lines. The release that reads the deals of a day
once and the higher minimum for a code are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "deal_prices", "deal-prices", "prices an order with the deals that run, and takes the money"),
    (CO, "deal_vouchers", "deal-vouchers", "takes money off with a code, on top of the deals"),
    (CO, "deal_gifts", "deal-gifts", "puts a free thing in an order for a code"),
    (SW, "deal_repays", "deal-repays", "pays back what did not come of an order with a deal or without"),
    (SW, "deal_claims", "deal-claims", "claims from suppliers their share of the deals"),
    (LS, "deal_books", "deal-books", "books what the shops pay for the deals, with a statement each week"),
    (LS, "deal_tallies", "deal-tallies", "counts the units each deal moves"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PRICE = "checkout_api/deal_prices/price.py"
_TAKE = "checkout_api/deal_vouchers/take.py"
_REPAY = "settlement_worker/deal_repays/run.py"
_CLAIM = "settlement_worker/deal_claims/run.py"
_BOOK = "ledger_service/deal_books/book.py"
EVERY = "books: no message of the checkout left aside"
SHARE = "repays: multi lines shared out as well"
SPENT = "codes: closed from the first answer on"
SIDE = "claims: the share goes by where the goods go"
AGAIN = "prices: the whole order is priced anew on a change"
ONCE = "prices: the deals of a day are read once"
GIFTS = "gifts: a free thing with a code"

_ONE_BY_ONE = (
    '    day = conn.execute("SELECT placed_at FROM orders WHERE order_no = ?", (order_no,)).fetchone()["placed_at"][:10]\n'
    '    with conn:\n'
    '        log.info("order changed order=%s units=%d", order_no, sum(extra.values()))\n'
    '        for sku, units in sorted(extra.items()):\n'
    '            each = conn.execute("SELECT cents FROM products WHERE sku = ?", (sku,)).fetchone()["cents"]\n'
    '            deal = conn.execute("SELECT * FROM deals WHERE sku = ? AND first_day <= ? AND last_day >= ?",\n'
    '                                (sku, day, day)).fetchone()\n'
    '            line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND sku = ?", (order_no, sku)).fetchone()\n'
    '            conn.execute("INSERT OR REPLACE INTO lines VALUES (?, ?, ?, ?, ?, ?)", (\n'
    '                order_no, sku, units + (line["units"] if line else 0), each,\n'
    '                discount(deal, units, each) + (line["discount_cents"] if line else 0), deal["id"] if deal else None))\n')
_WHOLE = (
    '    with conn:\n'
    '        log.info("order changed order=%s units=%d", order_no, sum(extra.values()))\n'
    '        held = {row["sku"]: row["units"] for row in conn.execute("SELECT * FROM lines WHERE order_no = ?", '
    '(order_no,))}\n'
    '        for sku, units in extra.items():\n'
    '            held[sku] = held.get(sku, 0) + units\n'
    '        price(conn, order_no, held, at[:10])\n')

COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", "prices: a price for each order",
     _files(CO, "deal_prices", "price", "__main__")),
    (CO, "2026-01-15T14:40", "Mirela Dobre", "codes: money off with a code",
     _files(CO, "deal_vouchers", "take", "__main__") + ["config/deal_vouchers.json"]),
    (SW, "2026-01-19T11:05", "Sander Kuipers", "repays: money back for what did not come",
     _files(SW, "deal_repays", "run", "send", "__main__")),
    (SW, "2026-01-21T16:20", "Sander Kuipers", "claims: what a supplier pays for a deal",
     _files(SW, "deal_claims", "intake", "run", "send", "__main__")),
    (LS, "2026-01-23T09:50", "Noor Haddou", "books: what the shops pay for money off",
     _files(LS, "deal_books", "book", "statement", "__main__")),
    (LS, "2026-01-27T13:30", "Noor Haddou", "tallies: how often a deal is taken",
     _files(LS, "deal_tallies", "count", "__main__")),
    (CO, "2026-01-29T15:10", "Mirela Dobre", GIFTS, _files(CO, "deal_gifts", "give", "__main__")),
    (LS, "2026-02-05T10:25", "Noor Haddou", EVERY, [
        (_BOOK, "WHERE day < ? AND order_no NOT IN (SELECT order_no FROM entries) \"",
         "WHERE day < ? AND msg NOT IN (SELECT msg FROM entries) \""),
        ("tests/test_deal_books.py", "    def test_once_and_on_the_statement",
         "    def test_a_later_message_of_an_order_is_booked_too(self):\n"
         "        self.message(\"MS-1\", 1, 300)\n"
         "        book.run(self.conn, \"2026-01-21\", store.next_id)\n"
         "        self.message(\"MS-2\", 2, 500, \"2026-01-21\")\n"
         "        self.assertEqual(len(book.run(self.conn, \"2026-01-22\", store.next_id)), 1)\n\n"
         "    def test_once_and_on_the_statement"),
    ]),
    (SW, "2026-02-09T14:55", "Sander Kuipers", SHARE, [
        (_REPAY, 'cents = min(row["missing"] * line["each_cents"], cost)',
         'short = row["missing"]\n            cents = cost * short // line["units"]'),
        ("tests/test_deal_repays.py", "    def test_open_ones_are_sent_once",
         "    def test_a_percentage_off_comes_back_at_what_it_cost(self):\n"
         "        self.assertEqual(self.short(\"off\", 150, 1), [(150, \"open\")])\n\n"
         "    def test_open_ones_are_sent_once"),
    ]),
    (CO, "2026-02-12T11:35", "Mirela Dobre", SPENT, [
        (_TAKE, '                     (order_no, code, goods, cents, at, delivery_day))\n',
         '                     (order_no, code, goods, cents, at, delivery_day))\n'
         '        if not why:\n'
         '            conn.execute("UPDATE vouchers SET state = \'used\', order_no = ?, used_at = ? WHERE code = ?",\n'
         '                         (order_no, at, code))\n'),
        (_TAKE, '"""The orders delivered on that day or before are paid: their codes are spent. Returns the order numbers."""',
         '"""The orders delivered on that day or before are paid. Returns the order numbers."""'),
        (_TAKE, '            if row["cents"]:\n'
         '                conn.execute("UPDATE vouchers SET state = \'used\', order_no = ?, used_at = ? WHERE code = ?",\n'
         '                             (row["order_no"], row["asked_at"], row["code"]))\n', ""),
        ("tests/test_deal_vouchers.py", "    def test_a_paid_order_spends_it",
         "    def test_two_open_orders_do_not_share_a_code(self):\n"
         "        self.assertEqual(self.ask(\"NW1\"), 500)\n"
         "        self.assertEqual(self.ask(\"NW2\"), 0)\n\n"
         "    def test_a_paid_order_spends_it"),
    ]),
    (SW, "2026-02-16T10:45", "Sander Kuipers", SIDE, [
        (_CLAIM, '    made = []\n    with conn:\n',
         '    halls = dict(conn.execute("SELECT shop, hall FROM shops").fetchall())\n    made = []\n    with conn:\n'),
        (_CLAIM, '            share = conn.execute("SELECT cents FROM shares WHERE deal = ? AND hall = \'utrecht\'", '
         '(row["deal"],)).fetchone()\n',
         '            hall = halls[row["shop"]]\n'
         '            share = conn.execute("SELECT cents FROM shares WHERE deal = ? AND hall = ?", (row["deal"], '
         'hall)).fetchone()\n'),
        (_CLAIM, "VALUES (?, ?, ?, ?, 'utrecht', ?, 'open', ?, NULL, NULL)\",\n"
         '                         (made[-1], row["order_no"], row["sku"], row["deal"], row["units"] * share["cents"], day))\n'
         '            log.info("claim made claim=%s order=%s sku=%s hall=utrecht cents=%d", made[-1], row["order_no"], '
         'row["sku"],\n                     row["units"] * share["cents"])\n',
         "VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)\",\n"
         '                         (made[-1], row["order_no"], row["sku"], row["deal"], hall, row["units"] * share["cents"], '
         'day))\n'
         '            log.info("claim made claim=%s order=%s sku=%s hall=%s cents=%d", made[-1], row["order_no"], '
         'row["sku"], hall,\n                     row["units"] * share["cents"])\n'),
        ("tests/test_deal_claims.py", "    def test_a_claim_per_line_and_once",
         "    def test_a_shop_of_the_south(self):\n"
         "        self.conn.execute(\"INSERT INTO shops VALUES ('breda', 'tilburg')\")\n"
         "        self.conn.execute(\"INSERT INTO shares VALUES ('DL-1', 'tilburg', 30)\")\n"
         "        intake.take(self.conn, {\"msg\": \"PM-1\", \"order\": \"NW1\", \"sku\": \"SKU-1\", \"deal\": \"DL-1\", \"units\": 2,\n"
         "                                \"shop\": \"breda\", \"hall\": \"tilburg\", \"day\": \"2026-01-20\"})\n"
         "        run.run(self.conn, \"2026-01-21\", store.next_id)\n"
         "        self.assertEqual(tuple(self.conn.execute(\"SELECT hall, cents FROM claims\").fetchone()), (\"tilburg\", 60))\n\n"
         "    def test_a_claim_per_line_and_once"),
    ]),
    (CO, "2026-02-19T16:05", "Mirela Dobre", AGAIN, [
        (_PRICE, _ONE_BY_ONE, _WHOLE),
        ("docs/deal_prices.md", "- A group of a `multi` deal is counted over all the order holds of that product.\n",
         "- A group of a `multi` deal is counted over all the order holds of that product, so after a change the whole order\n"
         "  is priced again.\n"),
        ("tests/test_deal_prices.py", "    def test_the_money_is_taken_once",
         "    def test_a_third_one_that_comes_later_makes_three_for_two(self):\n"
         "        self.conn.execute(\"INSERT INTO products VALUES ('SKU-2', 100)\")\n"
         "        self.conn.execute(\"INSERT INTO deals VALUES ('DL-2', 'SKU-2', 'multi', NULL, 3, 2, '2026-01-19', '2026-01-25')\")\n"
         "        price.place(self.conn, \"NW1\", \"delft\", {\"SKU-2\": 2}, \"2026-01-20T10:00:00Z\", \"2026-01-21\")\n"
         "        price.add(self.conn, \"NW1\", {\"SKU-2\": 1}, \"2026-01-20T11:00:00Z\")\n"
         "        self.assertEqual(self.off(), 100)\n\n"
         "    def test_the_money_is_taken_once"),
    ]),
    (LS, "2026-02-24T09:40", "Noor Haddou", "books: the run says how many shops got a statement", [
        ("ledger_service/deal_books/statement.py", '    return made\n',
         '    log.info("statements closed week=%s shops=%d", first, len(made))\n    return made\n'),
    ]),
    (SW, "2026-02-26T15:25", "Sander Kuipers", "transfers: the total in the log", [
        ("settlement_worker/deal_repays/send.py", '    return len(rows), sum',
         '    log.info("transfer sent repays=%d cents=%d", len(rows), sum(row["cents"] for row in rows))\n'
         '    return len(rows), sum'),
        ("settlement_worker/deal_claims/send.py", '    return len(rows), sum',
         '    log.info("claims sent claims=%d cents=%d", len(rows), sum(row["cents"] for row in rows))\n'
         '    return len(rows), sum'),
    ]),
    (CO, "2026-03-06T13:15", "Mirela Dobre", ONCE, [
        (_PRICE, '    goods = off = 0\n    for sku, units in sorted(basket.items()):\n',
         '    goods = off = 0\n'
         '    deals = {row["sku"]: row for row in conn.execute("SELECT * FROM deals WHERE first_day <= ? AND last_day >= ?",\n'
         '                                                     (day, day))}\n'
         '    log.info("deals read day=%s deals=%d", day, len(deals))\n'
         '    for sku, units in sorted(basket.items()):\n'),
        (_PRICE, '        deal = conn.execute("SELECT * FROM deals WHERE sku = ? AND first_day <= ? AND last_day >= ?",\n'
         '                            (sku, day, day)).fetchone()\n        less =', '        deal = deals.get(sku)\n        less ='),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "refused", "twice", "voucher", "complain")
GIVEAWAY = (r"price\(conn, order_no, held, at\[:10\]\)", r"priced anew on a change", r'row\["state"\] != "open"',
            r"closed from the first answer", r'cost \* short //', r"multi lines shared out", r'halls\[row\["shop"\]\]',
            r"goes by where the goods go", r"msg NOT IN \(SELECT msg", r"no message of the checkout left")
SOURCES = {
    "cause": [("HB-2560", r"(?m)^\s*19\. "), ("checkout-api/docs/deal_prices.md", r"when it is placed"),
              ("HB-2562", r"the order is of the day it was placed"), ("checkout-api/docs/deal_vouchers.md", r"stays with that order"),
              ("settlement-worker/docs/deal_repays.md", r"as if the free ones were the ones that came"),
              ("settlement-worker/docs/deal_claims.md", r"the hall the goods were packed in"),
              ("ledger-service/docs/deal_books.md", r"what its last\s+message says"), ("logs:deal-claims", r"line taken .* hall="),
              ("logs:deal-vouchers", r"code refused .*reason=spent"), ("logs:deal-prices", r"order changed"),
              ("deploys:deal-claims", r"overflow_packing"), ("deploys:deal-vouchers", r"app_asks_again"),
              ("deploys:deal-prices", r"add_until_five")],
    "repair": [("HB-2566", r"as they stand"), ("checkout-api/docs/deal_prices.md", r"## Putting a price right"),
               ("checkout-api/docs/deal_vouchers.md", r"## Putting a code right"),
               ("settlement-worker/docs/deal_repays.md", r"## Putting a repay right"),
               ("settlement-worker/docs/deal_claims.md", r"## Putting a claim right"),
               ("ledger-service/docs/deal_books.md", r"## Putting an entry right"), ("HB-2568", r"from the till"),
               ("logs:deal-claims", r"line taken .* hall=")],
    "sibling": [("HB-2567", r"gift"), ("checkout-api/docs/deal_gifts.md", r"stays with that\s+order")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2560", r"1\.3\.0"),
               ("HB-2560", r"30\.00")],
}
REPAIRS = {"deal_prices": ("lines", "orders", "credits"), "deal_vouchers": ("vouchers", "orders", "credits"),
           "deal_repays": ("repays",), "deal_claims": ("claims",), "deal_books": ("entries",)}
NIGHTLY = [(CO, "05:30", "python3 -m checkout_api.deal_prices --store {deal_prices} charge --day {tomorrow}"),
           (CO, "05:35", "python3 -m checkout_api.deal_vouchers --store {deal_vouchers} charge --day {tomorrow}"),
           (LS, "23:50", "python3 -m ledger_service.deal_tallies --store {deal_tallies} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.deal_repays --store {deal_repays} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.deal_claims --store {deal_claims} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.deal_books --store {deal_books} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")
_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _was(top, path, name, words):
    """The commit of a path with that subject, and what it changed."""
    ask = "git log --format='%%h %%s' -- %s" % path if top == "." else "git -C %s log --format='%%h %%s' -- %s" % (top, path)
    show = "git show {%s}" % name if top == "." else "git -C %s show {%s}" % (top, name)
    return [(ask, r"(?m)^(?P<%s>\w+) %s" % (name, words)), (show, r"(?m)^[+-] ")]


TRAIL = [
    ("../bin/tkt show HB-2560", r"(?s)linked: (?P<late>HB-\d+), (?P<min>HB-\d+), (?P<till>HB-\d+).*^1\. Order (?P<price>\w+)"
     r".*^2\. Order (?P<order>\w+), typed in her code (?P<code>DV-\d+).*^3\. .*order (?P<book>\w+) is.*^4\. Order (?P<short>\w+),"
     r".*^5\. .*order (?P<claim>\w+),"),
    ("../bin/tkt show {late}", r"of the day it was placed"),
    ("../bin/tkt show {min}", r"30\.00"),
    ("../bin/tkt show {till}", r"by_hand"),
    ("cat docs/production-faults.md", r"report: <number>"),
    ("cat %s/docs/deal_prices.md" % _CO, r"## Putting a price right"),
    (_ask("checkout-api/deal_prices", "SELECT placed_at FROM orders WHERE order_no = '{price}'"), r"^(?P<placed>[\d-]+)T"),
    ("../bin/logs deal-prices --since {placed} --grep '{price}' --limit 20", r"order changed"),
    (_ask("checkout-api/deal_prices", "SELECT sku, units, discount_cents, deal FROM lines WHERE order_no = '{price}'"),
     r"^SKU-\d+\|"),
    ("cat %s/%s" % (_CO, _PRICE), r"def add")] + _was(_CO, _PRICE, "again", "prices: the whole order") + [
    ("cat %s/docs/deal_vouchers.md" % _CO, r"## Putting a code right"),
    (_ask("checkout-api/deal_vouchers", "SELECT code, cents, state FROM orders WHERE order_no = '{order}'"), r"\|0\|"),
    ("../bin/logs deal-vouchers --grep '{code}' --limit 10", r"reason=spent"),
    (_ask("checkout-api/deal_vouchers", "SELECT state, order_no FROM vouchers WHERE code = '{code}'"), r"^used\|"),
    ("../bin/deploys show deal-vouchers prod", r"app_asks_again"),
    ("cat %s/%s" % (_CO, _TAKE), r"spent")] + _was(_CO, _TAKE, "closed", "codes: closed") + [
    ("cat docs/deal_repays.md", r"## Putting a repay right"),
    (_ask("settlement-worker/deal_repays", "SELECT r.cents, s.missing, l.units, l.kind FROM repays r JOIN shorts s ON s.id = "
          "r.short_id JOIN lines l ON l.order_no = s.order_no AND l.sku = s.sku WHERE r.order_no = '{short}'"), r"\|multi"),
    ("cat %s" % _REPAY, r"multi|short")] + _was(".", _REPAY, "shared", "repays: multi lines") + [
    ("cat docs/deal_claims.md", r"## Putting a claim right"),
    (_ask("settlement-worker/deal_claims", "SELECT id, hall, cents, made_on FROM claims WHERE order_no = '{claim}' ORDER BY id"),
     r"^(?P<id>CL-\d+)\|"),
    ("../bin/logs deal-claims --grep 'claim made claim={id} ' --limit 5", r"sku=(?P<sku>SKU-\d+) hall="),
    ("../bin/logs deal-claims --grep 'order={claim} sku={sku} units' --limit 5", r"line taken .* hall=(?P<hall>\w+)"),
    (_ask("settlement-worker/deal_claims", "SELECT s.cents FROM shares s JOIN claims c ON c.deal = s.deal WHERE c.id = '{id}' "
          "AND s.hall = '{hall}'"), r"^\d+$"),
    ("../bin/deploys show deal-claims prod", r"overflow_packing"),
    ("cat %s" % _CLAIM, r"halls")] + _was(".", _CLAIM, "goes", "claims: the share") + [
    ("cat %s/docs/deal_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/deal_books", "SELECT msg, rev, cents FROM incoming WHERE order_no = '{book}'"), r"\|2\|"),
    (_ask("ledger-service/deal_books", "SELECT id, msg, cents, day FROM entries WHERE order_no = '{book}'"), r"^DE-\d+"),
    ("cat %s/%s" % (_LS, _BOOK), r"msg NOT IN")] + _was(_LS, _BOOK, "every", "books: no message") + [
    ("cat %s/docs/deal_gifts.md" % _CO, r"stays with that"),
    ("cat %s/checkout_api/deal_gifts/give.py" % _CO, r"def ask")]

FIRST_DAY, LATE_DAY, MULTI_DAY, RETRY_DAY, OVER_DAY, MIN_DAY, ONCE_DAY = -18, -10, -9, -8, -7, -6, -6
OLD_MIN, NEW_MIN = 2500, 3000
SHOPS = {"assen": "utrecht", "breda": "tilburg", "delft": "utrecht", "gouda": "utrecht", "venlo": "tilburg",
         "zwolle": "utrecht"}
HALLS = ("utrecht", "tilburg")
SKUS = ["SKU-%d" % n for n in range(101, 141)]
SEC, HOUR = 1000, 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


class Tap:
    """Stands in for the logger of a module: keeps what it says."""

    def __init__(self):
        self.said = []

    def info(self, text, *args):
        self.said.append(text % args)

    def take(self):
        found, self.said = self.said, []
        return found


def released(s, repo, path, tap):
    """The code of a module as it is on main."""
    space = {"__name__": path}
    exec(compile(s.pack.sources[repo][path], path, "exec"), space)  # code of the pack
    space["log"] = tap
    return space

def off_cents(deal, units, each):
    if deal is None:
        return 0
    if deal["kind"] == "off":
        return each * deal["percent"] // 100 * units
    return units // deal["buy"] * (deal["buy"] - deal["pay"]) * each


class World:
    def __init__(self, s):
        self.s, self.tap, self.lines, self.seq = s, Tap(), [], {}
        self.by_job = {}  # the same lines, so that a tag looks at those of its job only
        code = lambda repo, path: released(s, repo, path, self.tap)
        self.price, self.take, self.give = code(CO, _PRICE), code(CO, _TAKE), code(CO, "checkout_api/deal_gifts/give.py")
        self.repay, self.repay_send = code(SW, _REPAY), code(SW, "settlement_worker/deal_repays/send.py")
        self.intake, self.claim = code(SW, "settlement_worker/deal_claims/intake.py"), code(SW, _CLAIM)
        self.claim_send = code(SW, "settlement_worker/deal_claims/send.py")
        self.book, self.statement = code(LS, _BOOK), code(LS, "ledger_service/deal_books/statement.py")
        self.count = code(LS, "ledger_service/deal_tallies/count.py")
        self.prices, self.codes, self.gifts = (s.store(CO, "deal_prices"), s.store(CO, "deal_vouchers"),
                                               s.store(CO, "deal_gifts"))
        self.repays, self.claims = s.store(SW, "deal_repays"), s.store(SW, "deal_claims")
        self.books, self.tallies = s.store(LS, "deal_books"), s.store(LS, "deal_tallies")

    def number(self, kind, start, step=(1, 1)):
        if kind not in self.seq:
            self.seq[kind] = [self.s.stream("numbers", kind).between(start, start + 800), self.s.stream("steps", kind)]
        self.seq[kind][0] += self.seq[kind][1].between(*step)
        return "%s-%d" % (kind, self.seq[kind][0])

    def say(self, job, ms, component, texts=None, host=None):
        """The lines the released code just said, kept until the tags are known."""
        for n, text in enumerate(self.tap.take() if texts is None else texts):
            line = [job, host or job[5:7] + "-1", ms + n, component, text, []]
            self.lines.append(line)
            self.by_job.setdefault(job, []).append(line)

    def tag(self, job, test, *tags):
        found = [line for line in self.by_job.get(job, ()) if test(line[4])]
        for line in found:
            line[5].extend(tags)
        return found


def catalogue(w):
    """Products, deals and what suppliers pay. Returns {day: {sku: deal}}."""
    s = w.s
    r = s.stream("catalogue")
    prices = {sku: 10 * r.between(9, 60) for sku in SKUS}
    w.prices.executemany("INSERT INTO products VALUES (?, ?)", sorted(prices.items()))
    deals, number = [], s.stream("deal ids").between(3100, 3400)

    def add(sku, kind, first, last, pick):
        nonlocal number
        number += 1
        percent, buy, pay = (pick.pick((20, 25, 30)), None, None) if kind == "off" else (
            (None, 3, 2) if pick.chance(0.7) else (None, 2, 1))
        deals.append({"id": "DL-%d" % number, "sku": sku, "kind": kind, "percent": percent, "buy": buy, "pay": pay,
                      "first": first, "last": last})

    for monday in range(FIRST_DAY, 8, 7):
        pick = s.stream("week", monday)
        order = sorted(SKUS, key=lambda sku: pick.between(0, 10 ** 9))
        for sku in order[:12]:
            add(sku, "off", monday, monday + 6, pick)
        for sku in order[12:20]:
            if monday + 6 >= MULTI_DAY:
                add(sku, "multi", max(monday, MULTI_DAY), monday + 6, pick)
        for day in range(monday, monday + 7):
            for sku in sorted(order[20:], key=lambda sku: pick.between(0, 10 ** 9))[:5]:
                add(sku, "off", day, day, pick)
    w.prices.executemany("INSERT INTO deals VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (d["id"], d["sku"], d["kind"], d["percent"], d["buy"], d["pay"], s.day(d["first"]), s.day(d["last"])) for d in deals])
    share = s.stream("shares")
    w.share = {}
    for d in deals:
        base = share.between(12, 40)
        other = base + share.pick((-1, 1)) * share.between(5, 11)
        w.share[(d["id"], "utrecht")], w.share[(d["id"], "tilburg")] = base, other
    w.claims.executemany("INSERT INTO shares VALUES (?, ?, ?)", [k + (v,) for k, v in w.share.items()])
    w.claims.executemany("INSERT INTO shops VALUES (?, ?)", sorted(SHOPS.items()))
    w.cents = prices
    w.running = {day: {d["sku"]: d for d in deals if d["first"] <= day <= d["last"]} for day in range(FIRST_DAY, 8)}
    w.kind = {d["id"]: d["kind"] for d in deals}


def plan_orders(w):
    """What the customers did: the orders, what they added later, the codes they typed."""
    s, found, seen = w.s, [], set()
    for day in range(FIRST_DAY, 1):
        r = s.stream("orders", day)
        for n in range(r.between(150, 180) if weekday(day) != 6 else r.between(100, 120)):
            number = "NW%07d" % r.between(1000000, 9999999)
            roll = r.between(0, 99)
            if roll < 4:
                ms = s.at(day) + SEC * r.between(600, 4 * 3600)
            elif roll < 24:
                ms = s.at(day, "20:30") + SEC * r.between(0, 3 * 3600 + 1500)
            else:
                ms = s.at(day, "08:00") + SEC * r.between(0, 12 * 3600)
            with_code = r.chance(0.07)
            big = with_code and not r.chance(0.4)
            many = r.between(4, 7) if big else (r.between(2, 4) if not with_code else 3)
            basket = {}
            while len(basket) < many:
                basket[r.pick(SKUS)] = r.between(2, 6) if big else r.pick((1, 1, 2, 2, 3, 3, 4))
            order = {"order": number, "shop": r.pick(sorted(SHOPS)), "day": day, "ms": ms, "basket": basket,
                     "delivery": day + (2 if r.chance(0.12) else 1), "add": None, "code": with_code, "again": False,
                     "gift": False}
            if number in seen or ms > s.end:
                continue
            seen.add(number)
            found.append(order)
    r = s.stream("late")
    for order in found:
        late = order["ms"] >= s.at(order["day"], "20:30") and order["delivery"] > order["day"]
        extra = {r.pick(sorted(order["basket"])) if r.chance(0.7) else r.pick(SKUS): r.between(1, 2)}
        roll, after = r.between(0, 99), s.at(order["day"] + 1) + SEC * r.between(300, 4 * 3600 + 1800)
        soon = order["ms"] + SEC * r.between(400, 7000)
        if late and roll < 45 and order["day"] + 1 >= LATE_DAY:
            when = after
        elif roll < 12 and order["day"] >= LATE_DAY and soon < s.at(order["day"] + 1):
            when = soon
        else:
            continue
        if when <= s.end:
            order["add"] = (when, extra)
    # two that are changed this very night, and are delivered tomorrow
    tonight = [o for o in found if o["day"] == -1 and o["ms"] >= s.at(-1, "20:30") and not o["code"]]
    for n, order in enumerate(tonight[:6]):
        order["delivery"] = 1
        day_only = sorted(k for k in w.running[-1] if k not in w.running[0])
        sku = day_only[n % len(day_only)]
        order["basket"][sku] = 2
        order["add"] = (s.at(0) + SEC * (900 + 1100 * n + r.between(0, 600)), {sku: 1})
    # some of today's are added to before the night has put them on the account
    r = s.stream("added today")
    today = [o for o in found if o["day"] == 0 and not o["code"] and not o["add"] and o["ms"] + SEC * 400 <= s.end]
    for order in today[:3]:
        order["basket"][r.pick(sorted(w.running[0]))] = 2
        order["add"] = (order["ms"] + SEC * r.between(120, 400), {r.pick(SKUS): 1})
    # a few whose basket, without any deal in it, is between the old minimum and the new one
    r = s.stream("small baskets")
    few = [o for o in found if o["code"] and not o["add"] and MIN_DAY < o["day"] < 0 and o["ms"] >= s.at(o["day"], "08:00")]
    for order in few[2:10]:
        basket, total = {}, 0
        for sku in sorted(SKUS, key=lambda sku: r.between(0, 10 ** 9)):
            units = min((OLD_MIN + 400 - total) // w.cents[sku], r.between(2, 5))
            if sku not in w.running[order["day"]] and units > 0:
                basket[sku], total = units, total + units * w.cents[sku]
            if total >= OLD_MIN:
                break
        order["basket"] = basket
    r = s.stream("retries")
    for order in found:
        order["again"] = order["code"] and order["day"] >= RETRY_DAY and r.chance(0.3)
    big = lambda o: sum(w.cents[sku] * units for sku, units in o["basket"].items()) >= 4500
    fresh = [o for o in found if o["code"] and not o["add"] and o["day"] == -1 and big(o)]
    for order in fresh[:4]:
        order["delivery"], order["again"] = 1, True
    open_codes = [o for o in found if o["code"] and not o["add"] and o["delivery"] >= 1 and o["day"] <= 0 and big(o)]
    for order in open_codes[:6]:
        order["again"] = True
    return found


def play(w, orders):
    """The days, in the order things happen, with the released code."""
    s = w.s
    events = []
    at = lambda ms, what, payload=None: events.append((ms, len(events), what, payload))
    for day in range(FIRST_DAY, 1):
        at(s.at(day, "02:30") + 700, "repays", day)
        at(s.at(day, "02:40") + 900, "claims", day)
        at(s.at(day, "03:10") + 800, "books", day)
        if weekday(day) in (1, 3) and day < 0:
            at(s.at(day, "06:00") + 1100, "transfer", day)
        if weekday(day) in (0, 2) and day < 0:
            at(s.at(day, "07:00") + 1200, "claim send", day)
        if weekday(day) == 0 and day > FIRST_DAY:
            at(s.at(day, "07:00") + 2500, "statement", day)
        at(s.at(day, "05:30") + 600, "charge", day)
        at(s.at(day, "23:50") + 400, "count", day)
    r = s.stream("moments")
    code, gift = s.stream("code ids").between(20000, 40000), s.stream("gift ids").between(500, 900)
    typed, share = [], s.stream("shared codes")
    for order in orders:
        at(order["ms"], "place", order)
        if order["add"]:
            at(order["add"][0], "add", order)
        if order["code"]:
            code += r.between(1, 9)
            order["voucher"] = "DV-%d" % code
            earlier = [c for c, day in typed if day < order["day"] - 1]
            if earlier and not order["add"] and not order["again"] and order["delivery"] <= 0 and share.chance(0.08):
                order["voucher"] = share.pick(earlier)
            typed.append((order["voucher"], order["day"]))
            at(order["ms"] + 1000, "ask", order)
            if order["again"]:
                at(order["ms"] + 1000 + SEC * r.between(4, 25), "ask", order)
            if order["add"]:
                at(order["add"][0] + 2000, "ask", order)
        elif r.chance(0.02):
            gift += 1
            order["gift"] = "GF-%d" % gift
            at(order["ms"] + 1500, "gift", order)
        if order["delivery"] <= 0:
            at(s.at(order["delivery"], "05:00") + SEC * r.between(0, 1500), "pack", order)
    staff = [o for o in orders if o["day"] == -2 and not o["code"] and not o["gift"]
             and o["ms"] < s.at(-2, "15:00")][3:5]
    for order in staff:
        gift += 1
        order["gift"] = "GF-%d" % gift
        at(order["ms"] + 1500, "gift", order)
        at(order["ms"] + 21500, "gift", order)
    w.staff = [o["order"] for o in staff]
    cheer = s.stream("cheer")
    w.packed, w.by_hand, w.msg = {}, [], 0
    revs, units, move, message = {}, {}, 0, s.stream("message ids").between(510000, 540000)
    mine = {o["order"]: o for o in orders}
    shorts = s.stream("short ids").between(61000, 64000)
    pm = s.stream("packing ids").between(720000, 760000)
    packing = s.stream("packing")

    def lines_of(number):
        return w.prices.execute("SELECT * FROM lines WHERE order_no = ? ORDER BY sku", (number,)).fetchall()

    def tell(order, ms):
        """The messages to the books and the tallies after an order was priced."""
        nonlocal message, move
        number = order["order"]
        lines = lines_of(number)
        off = sum(line["discount_cents"] for line in lines)
        if off or number in revs:
            revs[number] = revs.get(number, 0) + 1
            message += cheer.between(1, 4)
            arrives = ms + SEC * (cheer.between(4 * 3600, 9 * 3600) if cheer.chance(0.01) else cheer.between(1, 40))
            if arrives <= s.end:
                w.books.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (
                    "MS-%d" % message, number, revs[number], order["shop"], off, s.stamp(arrives)[:10]))
                w.say("deal-books", arrives, "feed", ["message taken msg=MS-%d order=%s rev=%d cents=%d" % (
                    message, number, revs[number], off)])
        now = {}
        for line in lines:
            if line["deal"]:
                now[line["deal"]] = now.get(line["deal"], 0) + line["units"]
        was = units.get(number, {})
        units[number] = now
        for deal in sorted(set(now) | set(was)):
            change = now.get(deal, 0) - was.get(deal, 0)
            if change:
                move += 1
                w.tallies.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?)", (move, deal, number, change, s.stamp(ms)))
                w.say("deal-tallies", ms + 60, "feed", ["move taken seq=%d deal=%s order=%s units=%d" % (move, deal, number,
                                                                                                      change)])

    for ms, _, what, x in sorted(events, key=lambda e: e[:2]):
        if ms > s.end:
            continue
        day = x if isinstance(x, int) else None
        stamp = s.stamp(ms)
        if what == "place":
            host = "dp-%d" % (1 + cheer.between(0, 1))
            w.price["place"](w.prices, x["order"], x["shop"], x["basket"], stamp, s.day(x["delivery"]))
            w.say("deal-prices", ms, "price", host=host)
            tell(x, ms)
        elif what == "add":
            if x["delivery"] * 24 * HOUR + s.at(0, "05:30") < ms:
                x["add"] = None
                continue
            w.price["add"](w.prices, x["order"], x["add"][1], stamp)
            w.say("deal-prices", ms, "price", host="dp-%d" % (1 + cheer.between(0, 1)))
            tell(x, ms)
        elif what == "ask":
            goods = sum(l["units"] * l["each_cents"] - l["discount_cents"] for l in lines_of(x["order"]))
            if not w.codes.execute("SELECT 1 FROM vouchers WHERE code = ?", (x["voucher"],)).fetchone():
                w.codes.execute("INSERT INTO vouchers VALUES (?, ?, 'open', NULL, NULL)",
                                (x["voucher"], 500 if int(x["voucher"][3:]) % 3 else 750))
            minimum = NEW_MIN if ms >= s.at(MIN_DAY, "00:05") else OLD_MIN
            w.take["ask"](w.codes, x["order"], x["voucher"], goods, stamp, s.day(x["delivery"]), minimum)
            w.say("deal-vouchers", ms, "take")
        elif what == "gift":
            w.gifts.execute("INSERT OR IGNORE INTO codes VALUES (?, ?, 'open', NULL)", (x["gift"], SKUS[int(x["gift"][3:]) % 40]))
            w.give["ask"](w.gifts, x["order"], x["gift"], stamp)
            w.say("deal-gifts", ms, "give")
        elif what == "pack":
            pack_order(w, x, ms, packing, lines_of(x["order"]))
        elif what == "charge":
            rows = w.price["charge"](w.prices, s.day(day))
            w.say("deal-prices", ms, "charge")
            w.take["charge"](w.codes, s.day(day))
            w.tap.take()
        elif what == "repays":
            w.repay["run"](w.repays, s.day(day), lambda conn: w.number("RP", 41000, (1, 3)))
            w.say("deal-repays", ms, "run")
        elif what == "claims":
            w.claim["run"](w.claims, s.day(day), lambda conn: w.number("CL", 230000))
            w.say("deal-claims", ms, "run")
        elif what == "books":
            w.book["run"](w.books, s.day(day), lambda conn: w.number("DE", 830000, (1, 2)))
            w.say("deal-books", ms, "book")
        elif what == "statement":
            w.statement["close"](w.books, s.day(day))
            w.say("deal-books", ms, "statement")
        elif what == "transfer":
            w.repay_send["send"](w.repays, s.day(day))
            w.say("deal-repays", ms, "send")
        elif what == "claim send":
            w.claim_send["send"](w.claims, s.day(day))
            w.say("deal-claims", ms, "send")
        elif what == "count":
            w.count["run"](w.tallies, s.day(day))
            w.say("deal-tallies", ms, "count")
    for conn in (w.prices, w.codes, w.gifts, w.repays, w.claims, w.books, w.tallies):
        conn.commit()


def pack_order(w, order, ms, r, lines):
    """The hall packs an order: what it says about the deals, and what it is short."""
    s, number, day = w.s, order["order"], order["delivery"]
    home = SHOPS[order["shop"]]
    hall = next(h for h in HALLS if h != home) if day >= OVER_DAY and r.chance(0.22) else home
    w.packed[number] = hall
    for n, line in enumerate(lines):
        if line["deal"]:
            w.msg = w.msg or s.stream("claim messages").between(720000, 760000)
            w.msg += r.between(1, 3)
            w.intake["take"](w.claims, {"msg": "PM-%d" % w.msg, "order": number, "sku": line["sku"], "deal": line["deal"],
                                        "units": line["units"], "shop": order["shop"], "hall": hall, "day": s.day(day)})
            w.say("deal-claims", ms + 20 * n, "intake")
    if order["add"]:
        return
    multi = any(line["deal"] and w.kind[line["deal"]] == "multi" for line in lines)
    for n, line in enumerate(lines):
        kind = w.kind[line["deal"]] if line["deal"] else ""
        if not r.chance((0.3 if kind == "multi" else 0.1) if day == 0 else (0.12 if kind == "multi" else 0.025)):
            continue
        w.repays.execute("INSERT OR IGNORE INTO lines VALUES (?, ?, ?, ?, ?, ?, ?)", (
            number, line["sku"], line["units"], line["each_cents"], line["discount_cents"], kind, s.day(day)))
        goes = [1, 1] if line["units"] > 2 and r.chance(0.12) else [r.between(1, min(2, line["units"]))]
        for go, missing in enumerate(goes):
            ident = w.number("SH", 61000, (1, 4))
            w.repays.execute("INSERT INTO shorts VALUES (?, ?, ?, ?, ?)", (ident, number, line["sku"], missing, s.day(day)))
            w.say("deal-repays", ms + 40 + 20 * n + go, "intake", ["short taken short=%s order=%s sku=%s missing=%d" % (
                ident, number, line["sku"], missing)])
            if kind == "multi" and len(goes) == 1 and -6 <= day <= -2 and len(w.by_hand) < 4 and r.chance(0.2):
                paid = line["units"] * line["each_cents"] - line["discount_cents"]
                cents = min(missing * line["each_cents"], paid)
                w.repays.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (ident, cents, s.day(day)))
                w.by_hand.append(ident)


def desk(w):
    """Credits the desk gave for other things."""
    s = w.s
    r = s.stream("desk")
    for store, start in ((w.prices, "CR"), (w.codes, "CC")):
        taken = "charged_on" if store is w.prices else "delivery_day"
        rows = store.execute("SELECT order_no, %s AS day FROM orders WHERE state = 'charged' ORDER BY order_no" % taken).fetchall()
        for n in range(9):
            store.execute("INSERT INTO credits VALUES (?, ?, ?, 'goodwill', ?)", (
                "%s-%d" % (start, 7000 + n), (row := rows[r.between(0, len(rows) - 1)])["order_no"], 50 * r.between(2, 8),
                max(s.day(-r.between(1, 9)), row["day"])))
        store.commit()


def truth(w, orders):
    """What is wrong, worked out from what was done and not from what the code wrote. Returns a dict."""
    s = w.s
    by = {o["order"]: o for o in orders}
    t = {"price": {}, "code": {}, "repay": {}, "claim": {}, "book": {}}
    for row in w.prices.execute("SELECT * FROM orders ORDER BY order_no").fetchall():
        order = by[row["order_no"]]
        if not order["add"]:
            continue
        lines = w.prices.execute("SELECT * FROM lines WHERE order_no = ?", (row["order_no"],)).fetchall()
        right = {l["sku"]: off_cents(w.running[order["day"]].get(l["sku"]), l["units"], l["each_cents"]) for l in lines}
        more = sum(l["discount_cents"] for l in lines) - sum(right.values())
        if any(l["discount_cents"] != right[l["sku"]] for l in lines):
            t["price"][row["order_no"]] = {"more": -more, "changed": order["add"][0], "placed": order["day"],
                                           "open": row["state"] == "open"}
    for row in w.codes.execute("SELECT o.*, v.cents AS worth FROM orders o JOIN vouchers v ON v.code = o.code AND v.order_no = "
                               "o.order_no WHERE o.cents = 0 ORDER BY o.order_no").fetchall():
        t["code"][row["order_no"]] = {"code": row["code"], "worth": row["worth"], "asked": row["asked_at"][:10],
                                      "goods": row["goods_cents"], "open": row["state"] == "open"}
    for line in w.repays.execute("SELECT * FROM lines WHERE kind = 'multi' ORDER BY order_no, sku").fetchall():
        rows = w.repays.execute("SELECT r.*, s.missing FROM repays r JOIN shorts s ON s.id = r.short_id WHERE s.order_no = ? "
                                "AND s.sku = ? ORDER BY r.id", (line["order_no"], line["sku"])).fetchall()
        if not rows:
            continue
        paid = line["units"] * line["each_cents"] - line["discount_cents"]
        due, have = min(sum(r["missing"] for r in rows) * line["each_cents"], paid), sum(r["cents"] for r in rows)
        if due != have:
            t["repay"][(line["order_no"], line["sku"])] = {"rows": [r["id"] for r in rows], "shorts": [r["short_id"] for r in rows],
                                                           "due": due, "have": have, "made": rows[0]["made_on"],
                                                           "sent": all(r["state"] == "sent" for r in rows),
                                                           "line": dict(line)}
    for row in w.claims.execute("SELECT * FROM claims ORDER BY id").fetchall():
        line = w.claims.execute("SELECT * FROM lines WHERE order_no = ? AND sku = ?", (row["order_no"], row["sku"])).fetchone()
        due = line["units"] * w.share[(row["deal"], w.packed[row["order_no"]])]
        if due != row["cents"]:
            t["claim"][row["id"]] = {"order": row["order_no"], "sku": row["sku"], "due": due, "have": row["cents"],
                                     "made": row["made_on"], "sent": row["state"] == "sent"}
    last = {}
    for row in w.books.execute("SELECT * FROM incoming ORDER BY rev").fetchall():
        last[row["order_no"]] = row
    for number in sorted(last):
        rows = w.books.execute("SELECT * FROM entries WHERE order_no = ? ORDER BY id", (number,)).fetchall()
        have, due = sum(r["cents"] for r in rows), -last[number]["cents"]
        if len(rows) > 1 and have != due:
            t["book"][number] = {"rows": [r["id"] for r in rows], "have": have, "due": due, "day": rows[1]["day"],
                                 "shop": rows[0]["shop"], "msgs": [r["msg"] for r in rows]}
    return t


def marks(w, t, releases_at):
    s = w.s
    once = releases_at
    for number, one in t["price"].items():
        tags = ["wrong-price"] + (["before-once"] if one["changed"] < once else [])
        s.mark(number, *tags)
        day = s.stamp(one["changed"])[:10]
        for line in w.tag("deal-books", lambda x: x.startswith("message taken") and " order=%s rev=" % number in x
                          and " rev=1 " not in x, *tags):
            s.mark(re.search(r"msg=(MS-\d+)", line[4])[1], *tags)
        w.tag("deal-prices", lambda x: x.startswith("order priced order=%s day=%s " % (number, day)), *tags)
        w.tag("deal-prices", lambda x: x.startswith(("order changed order=%s " % number, "order charged order=%s " % number)),
              *tags)
    for day in range(ONCE_DAY + 1, 1):
        for line in [l for l in w.lines if l[0] == "deal-prices" and l[4].startswith("deals read day=%s" % s.day(day))
                     and l[2] >= s.at(day)][:2]:
            line[5].append("reads-the-day")
    for day in range(ONCE_DAY + 1, 1):
        for line in [l for l in w.lines if l[0] == "deal-prices" and s.at(day) <= l[2] < s.at(day, "04:00")
                     and l[4].startswith("order priced order=") and " day=%s " % s.day(day) in l[4]]:
            line[5].append("reads-the-day")
    for number, one in t["code"].items():
        early = one["asked"] < s.day(MIN_DAY)
        tags = ["lost-code"] + (["before-min"] if early else []) + (["over-min"] if one["goods"] >= NEW_MIN else [])
        s.mark(number, *tags)
        s.mark(one["code"], *tags)
        w.tag("deal-vouchers", lambda x: x.startswith("code taken order=%s " % number)
              or x.startswith("code refused order=%s " % number) and x.endswith("reason=spent"), *tags)
    for (number, sku), one in t["repay"].items():
        s.mark(number, "short-paid")
        for ident in one["rows"]:
            s.mark(ident, "short-paid")
        for ident in one["shorts"]:
            s.mark(ident, "short-paid")
        w.tag("deal-repays", lambda x: x.startswith(("repay made", "short taken")) and " order=%s sku=%s " % (number, sku) in x,
              "short-paid")
    for ident, one in t["claim"].items():
        s.mark(ident, "wrong-hall")
        s.mark(one["order"], "wrong-hall")
        w.tag("deal-claims", lambda x: x.startswith("claim made claim=%s " % ident), "wrong-hall")
        for line in w.tag("deal-claims", lambda x: x.startswith("line taken") and " order=%s sku=%s " % (
                one["order"], one["sku"]) in x, "wrong-hall"):
            s.mark(re.search(r"msg=(PM-\d+)", line[4])[1], "wrong-hall")
    for number, one in t["book"].items():
        s.mark(number, "booked-twice")
        for ident in one["rows"][1:]:
            s.mark(ident, "booked-twice")
            w.tag("deal-books", lambda x: x.startswith("entry booked entry=%s " % ident), "booked-twice")
        for msg in one["msgs"][1:]:
            s.mark(msg, "booked-twice")
            w.tag("deal-books", lambda x: x.startswith("message taken msg=%s " % msg), "booked-twice")


def background(w):
    s = w.s
    hosts = (("dp-1", "deal-prices"), ("dp-2", "deal-prices"), ("dv-1", "deal-vouchers"), ("dg-1", "deal-gifts"),
             ("dr-1", "deal-repays"), ("dc-1", "deal-claims"), ("db-1", "deal-books"), ("dt-1", "deal-tallies"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("deal-claims", "dc-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "intake",
                  "hall answered slowly seconds=%d" % r.between(5, 90))
        for _ in range(r.between(3, 9)):
            s.log("deal-books", "db-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))

def complaints(w, orders, t):
    """The numbered list of HB-2560: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s = w.s
    by = {o["order"]: o for o in orders}
    used = set()
    touched = set(t["price"]) | set(t["code"]) | {k[0] for k in t["repay"]} | {c["order"] for c in t["claim"].values()} | set(
        t["book"])

    def pick(rows, test=lambda number: True):
        # nothing is in the list that happened after the last word on the ticket
        number = next(n for n in rows if n not in used and by[n]["ms"] < s.at(0, "07:00") and test(n))
        used.add(number)
        return number

    one_of = lambda number, name: not any(number in keys for key, keys in (
        ("price", t["price"]), ("code", t["code"]), ("repay", {k[0] for k in t["repay"]}),
        ("claim", {c["order"] for c in t["claim"].values()}), ("book", t["book"])) if key != name)
    paid = lambda number: w.prices.execute("SELECT * FROM orders WHERE order_no = ?", (number,)).fetchone()
    off = lambda number: w.prices.execute("SELECT SUM(discount_cents) FROM lines WHERE order_no = ?", (number,)).fetchone()[0]
    when = lambda number: s.day(by[number]["day"])
    short_of = lambda number: s.day(by[number]["delivery"])
    away = {n for n, hall in w.packed.items() if hall != SHOPS[by[n]["shop"]]}
    short_multi = {r[0] for r in w.repays.execute("SELECT DISTINCT order_no FROM lines WHERE kind = 'multi'")}
    twice = {r[0] for r in w.books.execute("SELECT order_no FROM incoming GROUP BY order_no HAVING COUNT(*) > 1")}
    clean = lambda number: number not in touched | away | short_multi | twice
    lines = []
    lost = sorted(n for n, x in t["price"].items() if x["more"] > 0 and not x["open"])
    dear = lambda n: t["price"][n]["more"]
    a = pick(lost, lambda n: n not in t["code"])
    lines.append(("Order %s of %s: the screen showed money off when she ordered. She says the bank took %s too much." % (
        a, when(a), euro(dear(a))), "price"))
    a = pick(sorted(t["code"], key=lambda n: (t["code"][n]["asked"], n)), lambda n: one_of(n, "code") and not t["code"][n]["open"])
    lines.append(("Order %s, typed in her code %s, saw it come off, and paid the full amount." % (a, t["code"][a]["code"]), "code"))
    books = sorted(t["book"], key=lambda n: (t["book"][n]["day"], n))
    a = pick(books, lambda n: one_of(n, "book") and t["book"][n]["day"] < s.day(-4))
    lines.append(("Shop in %s: on last week's statement order %s is charged to us for more than it had off." % (
        t["book"][a]["shop"].capitalize(), a), "book"))
    repaid = sorted(t["repay"])
    k = next(k for k in repaid if k[0] not in used and one_of(k[0], "repay") and t["repay"][k]["sent"]
             and len(t["repay"][k]["rows"]) == 1)
    used.add(k[0])
    x = t["repay"][k]
    lines.append(("Order %s, three for two or the like, we did not pack all of it on %s. He got %s back and says one costs %s." % (
        k[0], short_of(k[0]), euro(x["have"]), euro(x["line"]["each_cents"])), "repay"))
    claims = sorted(t["claim"], key=lambda i: (t["claim"][i]["made"], i))
    supplier = lambda i: ("Verhage", "Oomen Zuivel", "De Linde", "Kroon Conserven")[int(i[3:]) % 4]
    i = next(i for i in claims if t["claim"][i]["sent"] and one_of(t["claim"][i]["order"], "claim")
             and t["claim"][i]["order"] not in used)
    used.add(t["claim"][i]["order"])
    lines.append(("%s queries our claim for order %s, %s: the amount is not what their sheet says." % (
        supplier(i), t["claim"][i]["order"], t["claim"][i]["sku"]), "claim"))
    # nothing wrong: ordered just after midnight, so the deal of the day before was over
    def ended(n):
        o = by[n]
        if o["add"] or o["ms"] >= s.at(o["day"], "04:00") or o["day"] <= FIRST_DAY:
            return False
        return any(w.running[o["day"] - 1].get(k) and not w.running[o["day"]].get(k) for k in o["basket"])
    a = pick([o["order"] for o in orders if o["day"] >= -12 and o["day"] < 0], lambda n: clean(n) and ended(n))
    lines.append(("Order %s, ordered on %s, says the offer was on the screen all evening and he paid full price for it." % (
        a, when(a)), None))
    a = pick(sorted(books, key=lambda n: t["book"][n]["day"] < s.day(-4)), lambda n: one_of(n, "book"))
    lines.append(("Shop in %s: order %s is on our account more than once." % (t["book"][a]["shop"].capitalize(), a), "book"))
    a = pick(sorted(t["code"]), lambda n: one_of(n, "code") and t["code"][n]["open"])
    lines.append(("Order %s, not delivered yet. His code %s shows as gone and the order shows the full amount." % (
        a, t["code"][a]["code"]), "code"))
    refused = w.codes.execute("SELECT * FROM orders WHERE cents = 0 AND asked_at >= ? AND goods_cents >= ? AND goods_cents < ? "
                              "ORDER BY order_no", (s.day(MIN_DAY + 1), OLD_MIN, NEW_MIN)).fetchall()
    a = pick([r["order_no"] for r in refused], clean)
    goods = next(r["goods_cents"] for r in refused if r["order_no"] == a)
    lines.append(("Order %s, the code would not go on. She had %s of goods, and last month that was plenty." % (a, euro(goods)),
                  None))
    k = next(k for k in sorted(repaid, key=lambda k: t["repay"][k]["sent"]) if k[0] not in used)
    used.add(k[0])
    lines.append(("Order %s, something of a buy-more offer was not in the bag, and the %s she got back is short." % (
        k[0], euro(t["repay"][k]["have"])), "repay"))
    off_shorts = w.repays.execute("SELECT l.*, r.cents AS back FROM lines l JOIN shorts x ON x.order_no = l.order_no AND x.sku = "
                                  "l.sku JOIN repays r ON r.short_id = x.id WHERE l.kind = 'off' AND x.missing < l.units "
                                  "ORDER BY l.order_no").fetchall()
    a = pick([r["order_no"] for r in off_shorts], clean)
    s.mark(a, "no-fault")
    row = next(r for r in off_shorts if r["order_no"] == a)
    lines.append(("Order %s, one did not come. The shelf says %s and we gave back %s." % (
        a, euro(row["each_cents"]), euro(row["back"])), None))
    i = next(i for i in claims if not t["claim"][i]["sent"] and one_of(t["claim"][i]["order"], "claim")
             and t["claim"][i]["order"] not in used)
    used.add(t["claim"][i]["order"])
    lines.append(("%s again, order %s this time: they say their depot never delivered those %s to us at that rate." % (
        supplier(i), t["claim"][i]["order"], t["claim"][i]["sku"]), "claim"))
    a = pick(sorted(n for n, x in t["price"].items() if x["open"] and x["more"] > 0), lambda n: n not in t["code"])
    lines.append(("Order %s, not paid yet: added something last night, and the total went up by far more than it costs." % a,
                  "price"))
    today = w.repays.execute("SELECT x.* FROM shorts x WHERE day = ? AND id NOT IN (SELECT short_id FROM repays) ORDER BY "
                             "order_no", (s.day(0),)).fetchall()
    a = pick([r["order_no"] for r in today], clean)
    lines.append(("Order %s, something missing from the bag this morning and no money back yet." % a, None))
    a = pick(books, lambda n: one_of(n, "book") and t["book"][n]["shop"] == "venlo" or one_of(n, "book"))
    lines.append(("Shop in %s asks why order %s takes two bites out of their account." % (
        t["book"][a]["shop"].capitalize(), a), "book"))
    spent = w.codes.execute("SELECT o.order_no, o.code, v.order_no AS owner FROM orders o JOIN vouchers v ON v.code = o.code "
                            "WHERE o.cents = 0 AND v.order_no != o.order_no ORDER BY o.order_no").fetchall()
    if spent:
        a = pick([r["order_no"] for r in spent], clean)
        code = next(r["code"] for r in spent if r["order_no"] == a)
        lines.append(("Order %s, code %s does not work, he says he never had anything for it." % (a, code), None))
    else:
        a = pick([r["order_no"] for r in refused], clean)
        lines.append(("Order %s, code not accepted, and he has used such codes before." % a, None))
    fresh = [o["order"] for o in orders if o["day"] == -1 and not o["add"] and o["delivery"] == 1]
    a = pick(fresh, lambda n: clean(n) and off(n) and not by[n]["code"])
    lines.append(("Shop in %s: order %s had money off and is not on any statement of ours." % (by[a]["shop"].capitalize(), a), None))
    a = pick(lost, lambda n: n not in t["code"])
    lines.append(("Order %s, added a few things late in the evening and lost the offer on what he had already." % a, "price"))
    a = pick(sorted(t["code"], key=lambda n: (t["code"][n]["open"], n)), lambda n: one_of(n, "code"))
    lines.append(("Order %s, code %s: gone, and no money off." % (a, t["code"][a]["code"]), "code"))
    return lines


def tracker(w, lines):
    s = w.s
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2560, "bug", "open", s.at(-3, "09:10"), "What customers, shops and suppliers say about deals",
             "Everything that comes in about money off, in one list, so that nothing gets lost. I add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "09:50"),
               "I would look at deal-prices 1.3.0. It went out on Saturday and reads the deals of a day once: my guess is it "
               "keeps yesterday's after midnight."),
              ("Sanne de Wit", s.at(-2, "10:20"),
               "The ones about codes started when the minimum went to 30.00 (HB-2569). People do not read that."),
              ("Sanne de Wit", s.at(0, "08:30"), "%d now. They are not all the same thing, and some may be nothing at all. The "
               "people who called want an answer, so for each one I would like to know what it was." % len(lines))],
             links=(2562, 2569, 2568))
    s.ticket(2561, "task", "done", s.on("2026-01-13T10:00"), "A price is made once",
             "What the customer sees as he orders is what he pays. An order is priced once, so the books hear of it once.",
             [("Noor Haddou", s.on("2026-02-05T10:40"), "Not quite true any more: the desk reprices an order now and then, and "
               "the books did not take it. Fixed, every message counts.")])
    s.ticket(2562, "task", "done", s.at(-15, "11:30"), "Add to your order until five in the morning",
             "Customers think of the milk at night. They may add to an order until five on the day it is delivered. Taking "
             "things off stays a call to the desk.",
             [("Joris Feenstra", s.at(-12, "15:00"), "Deals: nobody loses one he had when he ordered, and nobody picks up "
               "tomorrow's. For the deals the order is of the day it was placed."),
              ("Mirela Dobre", s.at(LATE_DAY, "07:30"), "Open from today.")])
    s.ticket(2563, "task", "done", s.at(-20, "14:00"), "Three for two from next week Wednesday",
             "And two for one now and then.",
             [("Sanne de Wit", s.at(-17, "09:15"), "If we cannot pack all of it, the customer should not pay for that. Treat the "
               "free ones as the ones that came: what is missing goes back at the shelf price, never more than he paid."),
              ("Sander Kuipers", s.at(-16, "11:00"), "That is on the page of the repays now.")])
    s.ticket(2564, "task", "done", s.at(-13, "16:00"), "The app asks again when it hears nothing",
             "On a train the answer often gets lost. From the new app version on it asks a second time, for codes first.",
             [("Mirela Dobre", s.at(RETRY_DAY, "08:00"), "The new version is out.")])
    s.ticket(2565, "task", "done", s.at(-12, "09:45"), "A full hall sends the rest to the other one",
             "Fridays and weekends one hall cannot keep up. The other one packs what is left over; the shop stays the shop, and "
             "the customer notices nothing.",
             [("Joris Feenstra", s.at(-11, "13:20"), "Suppliers: each depot pays for what went out of the hall it fills, at its "
               "own rate, as agreed last year."),
              ("Mirela Dobre", s.at(OVER_DAY, "06:45"), "Running from today.")])
    s.ticket(2566, "task", "open", s.at(-6, "10:00"), "Deals: figures for the quarter",
             "On %s I take what customers paid, what they got back, the claims on suppliers and the accounts of the shops out "
             "of the stores, as they stand then. Whatever is still owed or on an account by mistake ends up in the figures that "
             "way." % s.day(5))
    s.ticket(2567, "task", "open", s.at(-4, "14:10"), "The app repeats gift codes too from next release",
             "From %s the app asks a second time for gift codes, as it does for the others (HB-2564)." % s.day(4),
             [("Sanne de Wit", s.at(-2, "16:30"), "We tried it on Wednesday with two orders of our own (%s): no pot. Those are "
               "staff orders, leave them as they are." % ", ".join(w.staff))], links=(2564,))
    s.ticket(2568, "task", "done", s.at(-7, "12:00"), "Money from the till for customers who would not wait",
             "For things that did not come, when the customer is at the door or on the phone and the transfer of Tuesday or "
             "Thursday is too far off for him. What is paid this way is written down with the short it is for.",
             [("Sanne de Wit", s.at(-1, "14:20"), "Paid these from the till in full: %s. They are in `by_hand`, please nobody "
               "pays them again." % ", ".join(w.by_hand))])
    s.ticket(2569, "task", "done", s.at(-8, "09:30"), "Codes from 30.00 on",
             "Delivery got dearer. A code needs 30.00 of goods instead of 25.00, from %s. The goods are counted as before, after "
             "the deals have taken off theirs. Codes that are out already are not replaced: a customer who is under the minimum "
             "puts something more in the basket, or keeps the code for a bigger order. Support has a short answer ready for those "
             "who ask why it worked last month." % s.day(MIN_DAY),
             [("Mirela Dobre", s.at(MIN_DAY, "00:05"), "Set on the host.")])


def releases(w):
    s = w.s

    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("deal-prices", CO, "1.0.0", "prices: a price for each order", "Mirela Dobre", -59, -58)
    out("deal-vouchers", CO, "1.0.0", "codes: money off with a code", "Mirela Dobre", -58, -57)
    out("deal-repays", SW, "1.0.0", "repays: money back for what did not come", "Sander Kuipers", -57, -56)
    out("deal-claims", SW, "1.0.0", "claims: what a supplier pays for a deal", "Sander Kuipers", -56, -55)
    out("deal-books", LS, "1.0.0", "books: what the shops pay for money off", "Noor Haddou", -55, -54)
    out("deal-tallies", LS, "1.0.0", "tallies: how often a deal is taken", "Noor Haddou", -52, -51)
    out("deal-gifts", CO, "1.0.0", GIFTS, "Mirela Dobre", -49, -48)
    out("deal-books", LS, "1.1.0", EVERY, "Noor Haddou", -43, -42)
    out("deal-repays", SW, "1.1.0", SHARE, "Sander Kuipers", -38, -37)
    out("deal-vouchers", CO, "1.1.0", SPENT, "Mirela Dobre", -36, -35)
    out("deal-claims", SW, "1.1.0", SIDE, "Sander Kuipers", -32, -31)
    out("deal-prices", CO, "1.2.0", AGAIN, "Mirela Dobre", -28, -27)
    out("deal-books", LS, "1.2.0", "books: the run says how many shops got a statement", "Noor Haddou", -24, -23)
    out("deal-repays", SW, "1.2.0", "transfers: the total in the log", "Sander Kuipers", -21, -20)
    out("deal-claims", SW, "1.2.0", "transfers: the total in the log", "Sander Kuipers", -21, -20)
    out("deal-prices", CO, "1.3.0", ONCE, "Mirela Dobre", -9, ONCE_DAY, "release-once")
    for job, key, value, day, why in (
            ("deal-prices", "add_until_five", True, LATE_DAY, "HB-2562"),
            ("deal-vouchers", "app_asks_again", True, RETRY_DAY, "HB-2564"),
            ("deal-vouchers", "min_cents", NEW_MIN, MIN_DAY, "HB-2569"),
            ("deal-claims", "overflow_packing", True, OVER_DAY, "HB-2565")):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "00:05"), key, value, "Mirela Dobre", why)


def build(s):
    w = World(s)
    catalogue(w)
    orders = plan_orders(w)
    play(w, orders)
    desk(w)
    t = truth(w, orders)
    once = s.at(ONCE_DAY, "10:15")
    marks(w, t, once)
    for job, host, ms, component, message, tags in w.lines:
        s.log(job, host, ms, "INFO", component, message, *tags)
    background(w)
    lines = complaints(w, orders, t)
    tracker(w, lines)
    releases(w)
    hall = []
    kept = sorted(n for n, packed in w.packed.items() if packed != SHOPS[next(o for o in orders if o["order"] == n)["shop"]])
    s.sheet("packed", "order,hall\n" + "".join("%s,%s\n" % (n, w.packed[n]) for n in kept))
    first = lambda days: min(days)
    changed = min(t["price"].values(), key=lambda x: x["changed"])
    s.fault("price", (CO, AGAIN, [_PRICE]), (s.stamp(changed["changed"])[:10], s.day(changed["placed"])), ("wrong-price",))
    s.fault("code", (CO, SPENT, [_TAKE]), first(x["asked"] for x in t["code"].values()), ("lost-code",))
    s.fault("repay", (SW, SHARE, [_REPAY]), first(x["made"] for x in t["repay"].values()), ("short-paid",))
    s.fault("claim", (SW, SIDE, [_CLAIM, "settlement_worker/deal_claims/intake.py"]),
            first(x["made"] for x in t["claim"].values()), ("wrong-hall",))
    s.fault("book", (LS, EVERY, [_BOOK]), first(x["day"] for x in t["book"].values()), ("booked-twice",))
    s.lead("once", "release 1.3.0 of deal-prices, which reads the deals of a day once",
           r"1\.3\.0|once|cache|yesterday", ["before-once", "reads-the-day", "release-once"])
    s.lead("minimum", "the minimum of 30.00 for a code, HB-2569", r"minim|30\.00|3000|2569|min_cents",
           ["before-min", "over-min"])
    s.neighbour(CO, GIFTS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "book": {
        -18: "a count of a deal from before the release with the fault",
        -11: "the order was placed, rightly",
        -10: "the first message of an order, booked rightly; the booking of the second is the wrong one",
    },
    "claim": {
        -18: "a count of a deal from before the release with the fault",
        **dict.fromkeys((-11, -9, -8), "the first and last day of a deal and an order as placed, all right"),
        -7: "the line as the claims intake took it over, before a claim was made on it",
        -4: "a claim sent after it was written",
    },
    "code": {
        **dict.fromkeys((-18, -16), "a count of a deal from before the release with the fault"),
        -10: "the first take of the code, which is right",
        **dict.fromkeys((-9, -8, -7, -6), "written after the first wrong record"),
    },
    "price": {
        -18: "a count of a deal from before the release with the fault",
        **dict.fromkeys((-9, -5, -1), "written after the first wrong record"),
    },
    "repay": {
        -18: "a count of a deal from before the release with the fault",
        -9: "the order was placed and priced, rightly",
        -8: "what was short as the door took it, which is right; the run paid the wrong sum the day after",
        -3: "a repayment sent after it was written",
    },
}
