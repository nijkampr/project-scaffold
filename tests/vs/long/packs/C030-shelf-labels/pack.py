"""Six faults behind one list of complaints that the till takes another price than the tag on the shelf said. Since day -9
multi-buys do not split evenly and the till rounds each piece before it adds up. Buyers give afternoon prices since day -11,
and the night send tells the tags to hold them from midnight. A second tag vendor came on day -12 whose first answer only says
that its gateway has the message, and that is taken for shown; which messages failed afterwards is only in the log lines. Since
day -6 the night send leaves out a change whose price for one piece the tag has already, so the tags go on advertising offers
that have ended. Since day -7 a buyer puts a price right with a second change of the same start, and the till keeps the first.
And the statements to the shops, sent since day -13 with the closing Monday in them, charge that day's entries a week early.
Fruit that is sold by the kilo now and the new release of the till are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "label_prices", "label-prices", "takes over the price list as the buyers enter it"),
    (CO, "label_till", "label-till", "rings up the sales of the checkout lanes"),
    (SW, "label_batches", "label-batches", "sends prices to the electronic tags on the shelves"),
    (SW, "label_repays", "label-repays", "gives back what a lane took above the price on the shelf"),
    (SW, "label_feed", "label-feed", "keeps the shelf prices for the shopping app"),
    (LS, "label_books", "label-books", "books what the shops pay for price messages, with a statement each week"),
    (LS, "label_scores", "label-scores", "counts the messages each radio gateway carried"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PRICE, _RING = "checkout_api/label_till/price.py", "checkout_api/label_till/ring.py"
_SEND, _ACKS = "settlement_worker/label_batches/send.py", "settlement_worker/label_batches/acks.py"
_MAIN, _RETRY = "settlement_worker/label_batches/__main__.py", "settlement_worker/label_batches/retry.py"
_PAGE, _TEST = "docs/label_batches.md", "tests/test_label_batches.py"
_STMT = "ledger_service/label_books/statement.py"

PRICES, LANES = "prices: the list of the buyers", "checkout: price what is rung up"
SENDS, REPAYS = "batches: each night the new prices go to the tags", "repays: the difference goes back to the card"
BOOKS, SCORES = "books: two cents for each price that goes out", "scores: messages per gateway"
MULTI = "checkout: several for one amount"
EVENING = "batches: at the gateway the evening ahead, each with its moment"
VENDOR = "batches: take the second vendor, pricecast"
AGAIN = "batches: a failed one gets three more nights"
WEEK = "statements: up to and with the closing day"
SKIP = "batches: a tag is not told what it has"
ONE_READ = "checkout: one read of the price list per sale"
TOOL = "prices: a change is put right by another"
APP = "feed: prices for the app"
TOTAL = "checkout: a total for each sale in the log"

COMMITS = [
    (CO, "2026-01-15T11:10", "Mirela Dobre", PRICES, _files(CO, "label_prices", "entry", "__main__")),
    (CO, "2026-01-19T15:30", "Mirela Dobre", LANES, _files(CO, "label_till", "price", "ring", "__main__")),
    (SW, "2026-01-21T13:45", "Sander Kuipers", SENDS, _files(SW, "label_batches", "send", "acks", "__main__")),
    (SW, "2026-01-23T10:20", "Sander Kuipers", REPAYS, _files(SW, "label_repays", "send", "__main__")),
    (LS, "2026-01-27T14:00", "Noor Haddou", BOOKS,
     _files(LS, "label_books", "book", "statement", "__main__") + ["config/label_books.json"]),
    (LS, "2026-01-29T09:35", "Noor Haddou", SCORES, _files(LS, "label_scores", "count", "__main__")),
    (CO, "2026-02-04T16:05", "Mirela Dobre", MULTI, [
        (_PRICE, '        return (change["cents"] * qty + 500) // 1000\n',
         '        return (change["cents"] * qty + 500) // 1000\n'
         '    if change["multi"] > 1:\n'
         '        each = (change["multi_cents"] + change["multi"] // 2) // change["multi"]\n'
         '        groups, rest = divmod(qty, change["multi"])\n'
         '        return groups * change["multi"] * each + rest * change["cents"]\n'),
        ("docs/label_till.md", "weight, half a cent up.\n", "weight, half a cent up.\n"
         "- With a multi-buy price each full group of pieces costs the group price, and the pieces beyond it the price of one.\n"),
        ("tests/test_label_till.py", "    def test_a_weight(self):\n",
         "    def test_two_for_one_amount(self):\n"
         "        self.change(\"PH-1\", 189, \"2026-01-12T00:00:00Z\")\n"
         "        self.conn.execute(\"UPDATE changes SET multi = 2, multi_cents = 300\")\n"
         "        self.assertEqual(self.rung(\"2026-01-20T10:00:00Z\", qty=5), [789])\n\n"
         "    def test_a_weight(self):\n"),
    ]),
    (SW, "2026-02-09T11:25", "Sander Kuipers", EVENING, [
        (_SEND, 'for what waits in the queue."""\nimport logging\n',
         'for what waits in the queue."""\nimport datetime as dt\nimport logging\n'),
        (_SEND, "def run(conn, day):\n",
         "def later(day, days):\n    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()\n\n\n"
         "def run(conn, day):\n"),
        (_SEND, '    """The send of the night of day, for what has started by then. Returns the ids of the messages."""\n'
         '    moment = day + "T00:05:00Z"\n',
         '    """The send in the evening of day, for what starts by the end of the day after. Returns the ids of the messages."""\n'
         '    moment, until = day + "T22:00:00Z", later(day, 2) + "T00:00:00Z"\n'),
        (_SEND, "WHERE state = 'ok' AND starts <= ? AND entered <= ? AND NOT EXISTS \"",
         "WHERE state = 'ok' AND starts < ? AND entered <= ? AND NOT EXISTS \""),
        (_SEND, '                (moment, moment, shop["shop"])).fetchall()\n'
         '            made += [post(conn, shop["shop"], row, moment, moment) for row in rows]\n',
         '                (until, moment, shop["shop"])).fetchall()\n'
         '            made += [post(conn, shop["shop"], row, row["starts"][:10] + "T00:00:00Z", moment) for row in rows]\n'),
        (_PAGE, "- At 00:05 the night send puts out a message for each change that has started and that a shop does not have yet, and for\n"
         "  each shelf in `queue`. `sends` has every message.\n",
         "- At 22:00 the night send puts out a message for each change that starts by the end of the next day and that a shop does\n"
         "  not have yet, and for each shelf in `queue`. `sends` has every message.\n"
         "- A message says from when it holds (`show_from`). The gateway keeps it, and the tag shows it from then.\n"),
        (_TEST, '        self.assertEqual(len(send.run(self.conn, "2026-01-20")), 1)\n'
         '        self.assertEqual(send.run(self.conn, "2026-01-21"), [])\n',
         '        self.assertEqual(len(send.run(self.conn, "2026-01-19")), 1)\n'
         '        self.assertEqual(send.run(self.conn, "2026-01-20"), [])\n'),
    ]),
    (SW, "2026-02-11T15:10", "Sander Kuipers", VENDOR, [
        (_ACKS, 'log = logging.getLogger("acks")\n',
         'log = logging.getLogger("acks")\n\nWORDS = {"ACK": "received", "DONE": "shown", "NAK": "failed"}  # what pricecast says\n'),
        (_ACKS, '    status = message["status"]\n', '    status = WORDS.get(message["status"], message["status"])\n'),
        (_ACKS, '    log.info("status taken msg=%s status=%s", message["msg"], status)\n',
         '    log.info("status taken msg=%s status=%s", message["msg"], message["status"])\n'),
        (_PAGE, "- The gateway answers each message with `shown` or `failed`.",
         "- The tags come from two vendors (`vendor` in `shops`), lumo and pricecast. The gateway of each answers in words of its own.\n"
         "- The gateway answers each message with `shown` or `failed`."),
        (_TEST, "    def test_the_queue_gets_the_price_that_holds(self):\n",
         "    def test_the_words_of_pricecast(self):\n"
         "        self.change(\"PH-1\", 189, \"2026-01-20T00:00:00Z\")\n"
         "        msg, = send.run(self.conn, \"2026-01-19\")\n"
         "        self.assertTrue(self.status(msg, \"DONE\"))\n"
         "        self.assertEqual(self.conn.execute(\"SELECT state FROM sends\").fetchone()[0], \"shown\")\n\n"
         "    def test_the_queue_gets_the_price_that_holds(self):\n"),
    ]),
    (LS, "2026-02-13T16:20", "Noor Haddou", WEEK, [
        (_STMT, "WHERE day >= ? AND day < ? GROUP BY shop", "WHERE day >= ? AND day <= ? GROUP BY shop"),
    ]),
    (SW, "2026-02-16T14:40", "Sander Kuipers", AGAIN, [
        _RETRY, "config/label_batches.json",
        (_ACKS, '"""message: {"msg", "status": "shown" or "failed", "at"}. A message that fails is sent once more right away. Returns\n'
         '    whether the status changed the message."""\n',
         '"""message: {"msg", "status": "shown" or "failed", "at"}. Returns whether the status changed the message."""\n'),
        (_ACKS, '        if status == "failed" and row["attempt"] == 1:\n'
         '            conn.execute("UPDATE sends SET attempt = 2 WHERE msg = ?", (row["msg"],))\n'
         '            log.info("sent once more msg=%s", row["msg"])\n'
         '            return True\n', ""),
        (_MAIN, 'import argparse\nimport sys\n', 'import argparse\nimport json\nimport os\nimport sys\n'),
        (_MAIN, "import acks, send, store\n", "import acks, retry, send, store\n\n"
         "CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), \"config\",\n"
         "                      \"label_batches.json\")\n"),
        (_MAIN, '    one = sub.add_parser("status"',
         '    sub.add_parser("retry", help="the failed ones of earlier nights, again").add_argument("--day", required=True)\n'
         '    one = sub.add_parser("status"'),
        (_MAIN, '    else:\n        acks.take(',
         '    elif args.command == "retry":\n'
         '        with open(CONFIG, encoding="utf-8") as handle:\n'
         '            nights = json.load(handle)["nights"]\n'
         '        out.write("%d messages\\n" % len(retry.run(conn, args.day, nights)))\n'
         '    else:\n        acks.take('),
        (_PAGE, "A failed one is sent once more right away.\n",
         "A failed one is sent again at 22:30 on the\n"
         "  following nights until it shows, three times at most (`nights` in `config/label_batches.json`), as long as its price\n"
         "  is still the one that holds.\n"),
        (_TEST, "import acks, send, store\n", "import acks, retry, send, store\n"),
        (_TEST, "    def test_a_failed_message_is_sent_once_more(self):\n", "    def test_a_failed_message_goes_again_the_next_night(self):\n"),
        (_TEST, '        self.status(msg, "failed")\n        self.assertEqual(self.conn.execute("SELECT state FROM sends").fetchone()[0], "sent")\n'
         '        self.status(msg, "failed")\n        self.assertEqual(self.conn.execute("SELECT state FROM sends").fetchone()[0], "failed")\n'
         '        self.assertIsNone(self.conn.execute("SELECT cents FROM labels").fetchone())\n',
         '        self.status(msg, "failed")\n        self.assertIsNone(self.conn.execute("SELECT cents FROM labels").fetchone())\n'
         '        self.assertEqual(retry.run(self.conn, "2026-01-19", 3), [])\n'
         '        self.assertEqual(len(retry.run(self.conn, "2026-01-20", 3)), 1)\n'),
    ]),
    (CO, "2026-02-18T10:50", "Mirela Dobre", ONE_READ, [
        (_PRICE, 'def holding(conn, sku, moment):\n'
         '    """The change that holds for goods at a moment: of those that have started, the one that started last."""\n'
         '    return conn.execute("SELECT * FROM changes WHERE sku = ? AND state = \'ok\' AND starts <= ? AND entered <= ? "\n'
         '                        "ORDER BY starts DESC, entered DESC LIMIT 1", (sku, moment, moment)).fetchone()\n',
         'def started(conn, skus, moment):\n'
         '    """{sku: the changes that have started by a moment}, in the order they were entered, with one read of the list."""\n'
         '    found = {}\n'
         '    for row in conn.execute("SELECT * FROM changes WHERE state = \'ok\' AND starts <= ? AND entered <= ? AND sku IN (%s) "\n'
         '                            "ORDER BY entered, id" % ", ".join("?" * len(skus)), (moment, moment, *skus)):\n'
         '        found.setdefault(row["sku"], []).append(row)\n'
         '    return found\n\n\n'
         'def holding(changes):\n'
         '    """The change that holds for goods: of those that have started, the one that started last."""\n'
         '    return max(changes, key=lambda change: change["starts"], default=None)\n'),
        (_RING, '    made = []\n    with conn:\n',
         '    made = []\n'
         '    listed = price.started(conn, [item["sku"] for item in message["items"]], message["at"])\n'
         '    with conn:\n'),
        (_RING, 'price.holding(conn, item["sku"], message["at"])', 'price.holding(listed.get(item["sku"], []))'),
    ]),
    (SW, "2026-02-19T11:05", "Sander Kuipers", SKIP, [
        (_SEND, '            made += [post(conn, shop["shop"], row, row["starts"][:10] + "T00:00:00Z", moment) for row in rows]\n',
         '            for row in rows:\n'
         '                last = conn.execute("SELECT cents FROM sends WHERE shop = ? AND sku = ? ORDER BY rowid DESC LIMIT 1",\n'
         '                                    (shop["shop"], row["sku"])).fetchone()\n'
         '                if last is not None and last["cents"] == row["cents"]:\n'
         '                    log.info("left out, the tag has it shop=%s sku=%s change=%s cents=%d", shop["shop"], row["sku"],\n'
         '                             row["id"], row["cents"])\n'
         '                    continue\n'
         '                made.append(post(conn, shop["shop"], row, row["starts"][:10] + "T00:00:00Z", moment))\n'),
        (_PAGE, "- A message says from when it holds (`show_from`). The gateway keeps it, and the tag shows it from then.\n",
         "- A message says from when it holds (`show_from`). The gateway keeps it, and the tag shows it from then.\n"
         "- A change that would not alter what a tag shows gets no message for that shop.\n"),
    ]),
    (CO, "2026-02-20T13:20", "Mirela Dobre", TOOL, [
        ("docs/label_prices.md", "- A change that was entered wrong is withdrawn (`state`) and entered again.\n",
         "- A change that was entered wrong is put right by another with the same start. Of two with the same start the one\n"
         "  entered last holds.\n"),
    ]),
    (SW, "2026-02-24T11:40", "Sander Kuipers", APP, _files(SW, "label_feed", "build", "__main__")),
    (CO, "2026-02-26T15:15", "Mirela Dobre", TOTAL, [
        (_RING, "            made.append(ident)\n    return made\n",
         "            made.append(ident)\n"
         "        total = sum(row[0] for row in conn.execute(\"SELECT cents FROM lines WHERE sale = ?\", (message[\"sale\"],)))\n"
         "        log.info(\"sale closed sale=%s lines=%d cents=%d\", message[\"sale\"], len(made), total)\n"
         "    return made\n"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "differ", "complain", "mismatch", "overcharg")
GIVEAWAY = (r"// change\[.multi.\]", r"\[.starts.\]\[:10\] \+", r"WORDS = \{.ACK", r'last\[.cents.\] == row',
            r"day <= \? GROUP", "left out, the tag", r"max\(changes, key", "several for one amount",
            "each with its moment", "take the second vendor", "not told what it has", "one read of the price list",
            "up to and with the closing day")

_SWD, _COD, _LSD = "settlement-worker/docs/", "checkout-api/docs/", "ledger-service/docs/"
SOURCES = {
    "cause": [("HB-2700", r"(?m)^\s*20\. "), ("HB-2704", r"3 for 2\.00"), (_COD + "label_prices.md", r"multi.*pieces for"),
              ("HB-2701", r"16:00"), (_SWD + "label_batches.md", r"price that holds at that"),
              ("HB-2702", r"`ACK` when it has a message"), ("logs:label-batches", r"status for a closed message msg=LM-\d+ status=NAK"),
              ("HB-2703", r"would not change a tag"), ("logs:label-batches", r"left out, the tag has it"),
              ("HB-2706", r"entered last is the price"), (_COD + "label_prices.md", r"entered last holds"),
              ("records:settlement-worker/label_batches", r"INSERT INTO \"?sends"), ("deploys:label-batches", r"running: version 1\.4\.0"),
              (_LSD + "label_books.md", r"from that Monday to the Sunday"),
              ("records:ledger-service/label_books", r"INSERT INTO \"?statements")],
    "repair": [("HB-2707", r"as they stand"), (_SWD + "label_repays.md", r"## Putting a repayment right"),
               (_SWD + "label_repays.md", r"`desk` has what the service desk"), (_COD + "label_till.md", r"nothing else does"),
               (_LSD + "label_books.md", r"## Putting an account right"), (_SWD + "label_batches.md", r"## Putting a shelf right"),
               (_SWD + "label_batches.md", r"gets a new message"), ("logs:label-batches", r"status=NAK")],
    "sibling": [("HB-2708", r"afternoon prices"), (_SWD + "label_feed.md", r"from the same moment")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2700", r"by the kilo"),
               ("HB-2700", r"1\.3\.0")],
}
REPAIRS = {"label_batches": ("sends", "labels", "queue"), "label_repays": ("repays",), "label_till": ("lines",),
           "label_books": ("entries",)}
_M = "python3 -m "
NIGHTLY = [(SW, "22:00", _M + "settlement_worker.label_batches --store {label_batches} send --day {today}"),
           (SW, "22:30", _M + "settlement_worker.label_batches --store {label_batches} retry --day {today}"),
           (SW, "22:40", _M + "settlement_worker.label_feed --store {label_feed} build --day {today}"),
           (LS, "03:10", _M + "ledger_service.label_books --store {label_books} book --day {tomorrow}"),
           (LS, "03:20", _M + "ledger_service.label_scores --store {label_scores} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer to the cards, and the statements of a Monday
def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought a change: which commits touched it, and what that one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


_TILL, _TAGS, _BOOKS = "checkout-api/label_till", "settlement-worker/label_batches", "ledger-service/label_books"
TRAIL = [
    ("../bin/tkt show HB-2700", r"(?s)linked: (?P<kilo>HB-\d+), (?P<figures>HB-\d+).*?sale (?P<sale>SA-\d+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt show {kilo}", r"weighed"),
    (_ask(_TILL, "SELECT sku, shop, at FROM lines WHERE sale = '{sale}' ORDER BY id LIMIT 1"),
     r"^(?P<sku>SK-\d+)\|(?P<shop>\w+)\|(?P<sold>[\d-]+)T"),
    (_ask(_TAGS, "SELECT msg, change FROM sends WHERE shop = '{shop}' AND sku = '{sku}' ORDER BY rowid LIMIT 1"),
     r"^(?P<msg>LM-\d+)\|PH-\d+"),
    (_ask(_BOOKS, "SELECT change, day FROM feed WHERE msg = '{msg}'"), r"^PH-\d+\|\d{4}-"),
    (_ask(_BOOKS, "SELECT id, cents, day FROM entries WHERE ref = '{msg}'"), r"^(?P<entry>BE-\d+)\|2\|"),
    (_ask(_BOOKS, "SELECT id, week, cents FROM statements WHERE shop = '{shop}' AND sent_on > (SELECT day FROM entries WHERE id = "
          "'{entry}') ORDER BY sent_on LIMIT 1"), r"\|\d{4}-"),
    ("../bin/tkt search multi-buys", r"^(?P<threes>HB-\d+)"),
    ("../bin/tkt show {threes}", r"3 for 2\.00"),
    ("cat ../checkout-api/docs/label_till.md", r"full group"),
    ("cat ../checkout-api/checkout_api/label_till/price.py", r"def holding")]
TRAIL += _by("../checkout-api", "checkout_api/label_till/price.py", MULTI, "multi") + [
    ("cat docs/label_batches.md", r"price that holds at that"),
    ("../bin/tkt search pricecast", r"^(?P<vendor>HB-\d+)"),
    ("../bin/tkt show {vendor}", r"`ACK` when it has"),
    ("../bin/logs label-batches --grep 'status=NAK' --limit 40", r"closed message msg=(?P<lost>LM-\d+) status=NAK"),
    (_ask(_TAGS, "SELECT state, show_from, shop, sku FROM sends WHERE msg = '{lost}'"), r"^shown\|"),
    ("cat settlement_worker/label_batches/acks.py", r"WORDS")]
TRAIL += _by(".", "settlement_worker/label_batches/acks.py", VENDOR, "words") + [
    ("cat settlement_worker/label_batches/send.py", r"T00:00:00Z")]
TRAIL += _by(".", "settlement_worker/label_batches/send.py", EVENING, "evening") + [
    ("../bin/logs label-batches --grep 'left out' --limit 5", r"left out, the tag has it shop=(?P<bare>\w+) sku=(?P<offer>SK-\d+) change=PH"),
    (_ask(_TAGS, "SELECT cents, multi, multi_cents, starts FROM changes WHERE sku = '{offer}' ORDER BY starts"), r"^\d+\|[2-9]\|\d+\|"),
    (_ask(_TAGS, "SELECT cents, multi, show_from, state FROM sends WHERE shop = '{bare}' AND sku = '{offer}' ORDER BY rowid DESC "
          "LIMIT 1"), r"^\d+\|[2-9]\|")]
TRAIL += _by(".", "settlement_worker/label_batches/send.py", SKIP, "skip") + [
    ("cat ../checkout-api/docs/label_prices.md", r"entered last holds"),
    (_ask(_TAGS, "SELECT a.id, b.id FROM changes a JOIN changes b ON b.sku = a.sku AND b.starts = a.starts AND b.entered > "
          "a.entered ORDER BY b.entered LIMIT 1"), r"^(?P<first>PH-\d+)\|(?P<second>PH-\d+)"),
    (_ask(_TILL, "SELECT id, cents, starts, entered FROM changes WHERE id IN ('{first}', '{second}')"), r"^PH-\d+\|")]
TRAIL += _by("../checkout-api", "checkout_api/label_till/price.py", ONE_READ, "read") + [
    ("cat ../ledger-service/docs/label_books.md", r"Monday to the Sunday"),
    (_ask(_BOOKS, "SELECT s.id, s.cents, s.sent_on FROM statements s WHERE s.cents > (SELECT SUM(cents) FROM entries e WHERE "
          "e.shop = s.shop AND e.day >= s.week AND e.day < s.sent_on) ORDER BY s.sent_on LIMIT 1"), r"^SV-\w+-\d+\|\d+\|"),
    ("cat ../ledger-service/ledger_service/label_books/statement.py", r"day <= \?")]
TRAIL += _by("../ledger-service", "ledger_service/label_books/statement.py", WEEK, "week") + [
    ("cat docs/label_repays.md", r"## Putting a repayment right"),
    (_ask("settlement-worker/label_repays", "SELECT state, COUNT(*) FROM repays GROUP BY state"), r"^sent\|"),
    ("cat docs/label_feed.md", r"from the same moment"),
    ("cat settlement_worker/label_feed/build.py", r"T00:00:00Z"),
    ("../bin/deploys show label-till prod", r"version 1\.3\.0"),
]

SHOPS = ("amersfoort", "deventer", "haarlem", "leiden", "hengelo", "zeist")
SECOND = ("hengelo", "zeist")  # on pricecast from PRICECAST on
LOSING = ("deventer", "haarlem", "leiden")  # where a message of lumo can fail
FIRST_NIGHT, FIRST_SALE, PRICECAST, AGAIN_DAY, KILO_DAY, TOTAL_DAY = -21, -16, -12, -8, -6, -3
WEEK_DAY, SKIP_DAY = -13, -6
HOUR = 3600 * 1000
MINUTE = 60 * 1000
BUYERS = ("Femke Oost", "Daan Roelofs", "Yasmin Peet")

PLAIN = (
    "oat milk:189 rye bread:249 brown rice 1kg:219 red lentils:179 olive oil:749 coffee beans:699 green tea:229 "
    "peanut butter:329 honey jar:459 muesli:299 tomato passata:119 chickpeas:99 pasta penne:129 basmati rice:289 "
    "dark chocolate:199 rice cakes:139 orange juice:239 apple sauce:159 pickled gherkins:189 mustard:149 mayonnaise:219 "
    "vegetable stock:179 coconut milk:169 tinned tuna:249 sardines:199 crackers:159 oat biscuits:179 salted butter:279 "
    "gouda slices:329 plain yoghurt:145 quark:165 free range eggs:349 tofu:239 hummus:199 pesto:269 wraps:189 "
    "dish soap:159 toothpaste:229 shampoo:379 kitchen roll:299 toilet paper:549 bin bags:219 sponge pack:129 "
    "candles:399 matches:79 baking paper:149 flour:119 cane sugar:189 sea salt:99 black pepper:239 "
    "ground coffee:529 cheddar block:449 frozen berries:399 washing powder:849 cat food:619 sunflower oil:279 "
    "cereal flakes:319 foil roll:199")
MULTI_GOODS = (  # piece, then (pieces, amount) that split evenly, then the one that does not
    ("sparkling water", 89, (2, 160), (3, 200)), ("cola bottle", 199, (2, 360), (3, 500)), ("crisps", 169, (2, 320), (2, 299)),
    ("energy bar", 129, (2, 240), (3, 350)), ("cup soup", 219, (2, 400), (3, 599)), ("liquorice", 149, (2, 280), (2, 249)),
    ("iced coffee", 179, (2, 340), (3, 449)))
HOUR_GOODS = (("croissants 4 pack", 279), ("sourdough loaf", 389), ("sushi box", 649), ("salad bowl", 449),
              ("chicken wrap", 399), ("fruit cup", 249), ("quiche", 529), ("soup of the day", 359), ("sandwich", 329),
              ("cinnamon buns", 319))
CORRECTION_GOODS = (("maple syrup", 549), ("almond butter", 499), ("balsamic vinegar", 429), ("granola", 379),
                    ("dried figs", 339), ("cashew nuts", 459), ("laundry liquid", 699), ("olive tapenade", 289))
KILO_GOODS = (("bananas", 29, 189), ("apples", 45, 299), ("pears", 55, 329), ("lemons", 49, 349), ("onions", 19, 139),
              ("sweet potatoes", 89, 279))  # per piece before KILO_DAY, per kilo from then


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def vendor_of(shop, day):
    return "pricecast" if shop in SECOND and day >= PRICECAST else "lumo"


def on_the_tag(change, qty):
    """What the shelf said for so many pieces or grams."""
    if change["per"] == "kg":
        return (change["cents"] * qty + 500) // 1000
    if change["multi"] > 1:
        groups, rest = divmod(qty, change["multi"])
        return groups * change["multi_cents"] + rest * change["cents"]
    return change["cents"] * qty


def at_the_lane(change, qty):
    """What the released checkout takes."""
    if change["per"] == "kg":
        return (change["cents"] * qty + 500) // 1000
    if change["multi"] > 1:
        each = (change["multi_cents"] + change["multi"] // 2) // change["multi"]
        groups, rest = divmod(qty, change["multi"])
        return groups * change["multi"] * each + rest * change["cents"]
    return change["cents"] * qty


def goods_of(s):
    goods = []

    def add(name, group, cents, **more):
        goods.append(dict(sku="SK-%d" % (1001 + len(goods)), name=name, group=group, cents=cents, **more))

    for part in re.findall(r"([a-z0-9 ]+?):(\d+)", PLAIN):
        add(part[0].strip(), "plain", int(part[1]))
    for name, cents, even, odd in MULTI_GOODS:
        add(name, "multi", cents, even=even, odd=odd)
    for name, cents in HOUR_GOODS:
        add(name, "hour", cents)
    for name, cents in CORRECTION_GOODS:
        add(name, "correct", cents)
    for name, cents, kilo in KILO_GOODS:
        add(name, "kilo", cents, kilo=kilo)
    return goods


def price_list(s, goods):
    """Every change the buyers entered, in the order they entered them."""
    r, changes = s.stream("changes"), []

    def change(good, day, clock, cents, entered_day=None, entered=None, per="piece", multi=1, multi_cents=None, **more):
        on = day - 1 if entered_day is None else entered_day
        when = entered or s.at(on, "06:00") + r.between(0, 14 * 3600) * 1000
        row = dict(sku=good["sku"], name=good["name"], group=good["group"], per=per, cents=cents, multi=multi,
                   multi_cents=multi_cents, starts=s.at(day, clock), entered=when, buyer=r.pick(BUYERS), state="ok", day=day)
        row.update(more)
        changes.append(row)
        return row

    def moved(cents):
        step = r.between(2, 9) * 10 * r.pick((-1, 1))
        new = max(69, cents + step)
        return new if new != cents else cents + 30

    reductions = [d for d in range(-11, 0) if weekday(d) < 4]
    for number, good in enumerate(goods):
        own = s.stream("goods", good["sku"])
        first = dict(per="piece")
        change(good, FIRST_NIGHT + 1, "00:00", good["cents"], entered=s.at(FIRST_NIGHT, "09:00") + number * 40000, **first)
        cents = good["cents"]
        if good["group"] == "plain":
            day = -18 + own.between(0, 5)
            while day <= 0:
                cents = moved(cents)
                change(good, day, "00:00", cents)
                day += own.between(3, 9)
        elif good["group"] == "multi":
            change(good, own.between(-17, -14), "00:00", cents, multi=good["even"][0], multi_cents=good["even"][1])
            change(good, own.between(-9, -7), "00:00", cents, multi=good["odd"][0], multi_cents=good["odd"][1])
            change(good, own.between(-4, -2), "00:00", cents)  # the offer ends
        elif good["group"] == "hour":
            index = number % len(HOUR_GOODS)
            for day in (reductions[index % len(reductions)], reductions[(index + 4) % len(reductions)]):
                change(good, day, "16:00", (cents * 6 // 10) // 10 * 10 + 9)
                change(good, day + 1, "00:00", cents, entered_day=day - 1)
        elif good["group"] == "correct":
            index = sum(g["group"] == "correct" for g in goods[:number])
            day = (-7, -6, -5, -4, -6, -5, -3, -4)[index]
            right = cents + own.between(2, 6) * 10
            change(good, day, "00:00", right + own.between(4, 12) * 10, typo=True)
            change(good, day, "00:00", right, entered=s.at(day, "11:00") + own.between(0, 3000) * 1000, fix=True)
        else:
            change(good, KILO_DAY, "00:00", good["kilo"], per="kg")
    # one that was entered wrong before the buyers had their new tool: taken back the same day, and entered again
    victim = [g for g in goods if g["group"] == "plain"][s.stream("withdrawn").between(0, 30)]
    back = change(victim, -10, "00:00", victim["cents"] + 300, entered=s.at(-11, "09:12"), state="withdrawn")
    kept = [c for c in changes if c is not back and c["sku"] == victim["sku"] and -13 <= c["day"] <= -7]
    if not kept:
        change(victim, -10, "00:00", victim["cents"] + 30, entered=s.at(-11, "09:20"))
    changes.sort(key=lambda c: (c["entered"], c["sku"], c["starts"]))
    number = s.stream("change ids").between(41000, 43000)
    for row in changes:
        number += 1
        row["id"] = "PH-%d" % number
    return changes


def night_work(s, goods, changes):
    """What the released send and retry put out, what the gateways answered, and what each tag really showed."""
    r = s.stream("gateway")
    by_sku = {g["sku"]: g for g in goods}
    order = sorted(changes, key=lambda c: (c["starts"], c["entered"], c["id"]))
    msgs, number, sent = [], s.stream("msg ids").between(52000, 58000), set()
    left, told = [], {}

    def post(shop, change, show_from, ms, attempt, night):
        nonlocal number
        number += 1
        msg = dict(id="LM-%d" % number, shop=shop, change=change, show_from=show_from, sent=ms, attempt=attempt, night=night,
                   attempts=attempt, state="sent", state_at=None, true=None, lines=[])
        msgs.append(msg)
        told[(shop, change["sku"])] = change
        msg["lines"].append((ms, "send", "message sent msg=%s shop=%s sku=%s change=%s cents=%d from=%s attempt=%d" % (
            msg["id"], shop, change["sku"], change["id"], change["cents"], s.stamp(show_from), attempt), "out"))
        return msg

    def answer(msg):
        shop, change, night, good = msg["shop"], msg["change"], msg["night"], by_sku[msg["change"]["sku"]]
        ms = msg["sent"] + r.between(20, 500) * 1000

        def word(at, level, text, tag="said"):
            msg["lines"].append((at, "acks", text, tag))

        def shown(at, said):
            msg.update(state="shown", state_at=at, true=at)
            word(at, "INFO", "status taken msg=%s status=%s" % (msg["id"], said))

        if vendor_of(shop, night) == "pricecast":
            msg.update(state="shown", state_at=ms)
            word(ms, "INFO", "status taken msg=%s status=ACK" % msg["id"])
            later = ms + r.between(60, 700) * 1000
            if good["group"] == "plain" and s.stream("nak", shop, change["id"]).chance(0.09):
                word(later, "INFO", "status for a closed message msg=%s status=NAK" % msg["id"], "nak")
                msg["nak"] = True
            else:
                msg["true"] = ms
                word(later, "INFO", "status for a closed message msg=%s status=DONE" % msg["id"])
            return
        lost = False
        if good["group"] == "plain" and shop != "amersfoort" and msg["attempt"] == 1 and night <= -2:
            previous = [c for c in order if c["sku"] == change["sku"] and c["starts"] < change["starts"] and c["state"] == "ok"]
            lost = bool(previous) and change["cents"] < previous[-1]["cents"] and s.stream("lost", shop, change["id"]).chance(0.22)
        if not lost:
            shown(ms, "shown")
        elif night < AGAIN_DAY:
            msg.update(attempt=2, attempts=1)
            word(ms, "INFO", "sent once more msg=%s" % msg["id"], "once")
            shown(ms + r.between(20, 200) * 1000, "shown")
        else:
            msg.update(state="failed", state_at=ms)
            word(ms, "INFO", "status taken msg=%s status=failed" % msg["id"])

    nights = []
    for night in range(FIRST_NIGHT, 0):
        ms = s.at(night, "22:00") + r.between(400, 3000)
        made = []
        for shop in sorted(SHOPS):
            for change in order:
                if change["state"] == "ok" and change["starts"] < s.at(night + 2) and change["entered"] <= s.at(night, "22:00") \
                        and (shop, change["id"]) not in sent:
                    ms += r.between(3, 25)
                    last = told.get((shop, change["sku"]))
                    if night >= SKIP_DAY and last is not None and last["cents"] == change["cents"]:
                        left.append((ms, night, shop, change))
                        continue
                    sent.add((shop, change["id"]))
                    made.append(post(shop, change, s.at(change["day"]), ms, 1, night))
        for msg in made:
            answer(msg)
        nights.append((ms + 50, "send", "night send finished day=%s messages=%d" % (s.day(night), len(made))))
        if night >= AGAIN_DAY:
            ms, again = s.at(night, "22:30") + r.between(400, 3000), []
            for msg in list(msgs):
                moment = s.at(night, "22:30")
                holds = max((c for c in order if c["sku"] == msg["change"]["sku"] and c["state"] == "ok"
                             and c["starts"] <= moment and c["entered"] <= moment),
                            key=lambda c: (c["starts"], c["entered"]))
                if msg["state"] == "failed" and msg["state_at"] < s.at(night, "22:00") and msg["attempt"] <= 3 and not any(
                        t["shop"] == msg["shop"] and t["change"] is msg["change"] and t["attempt"] > msg["attempt"]
                        for t in msgs) and holds is msg["change"]:
                    ms += r.between(3, 25)
                    again.append(post(msg["shop"], msg["change"], msg["show_from"], ms, msg["attempt"] + 1, night))
            for msg in again:
                answer(msg)
            nights.append((ms + 50, "retry", "retry finished day=%s messages=%d" % (s.day(night), len(again))))
    tags = {}
    for msg in msgs:
        if msg["true"] is not None:
            tags.setdefault((msg["shop"], msg["change"]["sku"]), []).append((max(msg["true"], msg["show_from"]), msg))
    for rows in tags.values():
        rows.sort(key=lambda row: row[0])
    return msgs, nights, tags, left


def tag_at(tags, shop, sku, ms):
    """The message a tag showed at a moment."""
    found = [msg for since, msg in tags.get((shop, sku), []) if since <= ms]
    return found[-1] if found else None


def lane_price(changes_of, sku, ms):
    """The change the released checkout takes: of the started ones the latest start, and of two the one entered first."""
    rows = [c for c in changes_of.get(sku, []) if c["state"] == "ok" and c["starts"] <= ms and c["entered"] <= ms]
    return max(rows, key=lambda c: c["starts"], default=None)


def sales(s, goods, changes, tags):
    """Every sale of the lanes, and for each line what the tag said for it."""
    changes_of = {}
    for change in changes:
        changes_of.setdefault(change["sku"], []).append(change)
    weights = [2 if g["group"] == "plain" else 3 for g in goods]
    hat = [g for g, weight in zip(goods, weights) for _ in range(weight)]
    found, lines = [], []
    for day in range(FIRST_SALE, 1):
        r = s.stream("sales", day)
        rows = []
        for shop in SHOPS:
            for _ in range(r.between(36, 44)):
                ms = s.at(day, "08:00") + r.between(0, 13 * 3600 - 1) * 1000 + r.between(0, 999)
                items = {}
                for _ in range(r.pick((1, 2, 2, 3, 3, 4, 5))):
                    good = r.pick(hat)
                    items[good["sku"]] = good
                rows.append((ms, shop, items, "PY-%06d" % r.between(100000, 999999), r.between(0, 1)))
        for ms, shop, items, payer, lane in sorted(rows, key=lambda row: row[:2]):
            if ms > s.end - 30000:
                continue
            sale = {"ms": ms, "day": day, "shop": shop, "payer": payer, "lane": lane, "lines": []}
            for sku, good in items.items():
                change = lane_price(changes_of, sku, ms)
                if change["per"] == "kg":
                    qty = r.between(15, 180) * 10 + r.between(0, 9)
                else:
                    qty = r.pick((1, 2, 3, 3, 4, 6, 7)) if change["multi"] > 1 else r.pick((1, 1, 1, 2, 2, 3))
                msg = tag_at(tags, shop, sku, ms)
                line = {"sale": sale, "good": good, "sku": sku, "qty": qty, "cents": at_the_lane(change, qty), "change": change,
                        "msg": msg, "said": on_the_tag(msg["change"], qty), "day": day, "repaid": 0, "repays": [], "desk": None}
                line["owed"] = max(0, line["cents"] - line["said"])
                sale["lines"].append(line)
                lines.append(line)
            found.append(sale)
    first = s.stream("sale ids").between(610000, 640000)
    number = s.stream("line ids").between(230000, 260000)
    for offset, sale in enumerate(found):
        sale["id"] = "SA-%d" % (first + offset)
        for line in sale["lines"]:
            number += 1
            line["id"] = "TL-%d" % number
            if line["owed"]:
                group = line["good"]["group"]
                line["fault"] = {"multi": "multi" if line["change"]["multi"] > 1 else "offer", "hour": "hour", "correct": "correct",
                                 "plain": "ack"}[group]
                if group == "plain" and not (sale["shop"] in SECOND and sale["day"] >= PRICECAST):
                    raise ValueError("a line of plain goods that is owed outside the second vendor: %s %s %s" % (
                        line["sku"], sale["shop"], sale["day"]))
    return found, lines


def reports(s, goods, changes, tags, found, lines, msgs, entries):
    """The numbered list of HB-2700: [(text, fault or None)], each from the records and with one thing behind it at most. Also
    returns the sales a report is about."""
    r = s.stream("reports")
    used, listed = set(), []
    owed = lambda sale: [x for x in sale["lines"] if x["owed"]]
    town = lambda sale: sale["shop"].capitalize()

    def fine(x):  # the tag had the price that holds, and the lane took what it said
        change = x["msg"]["change"]
        rows = [c for c in changes if c["sku"] == x["sku"] and c["state"] == "ok" and c["starts"] <= x["sale"]["ms"]
                and c["entered"] <= x["sale"]["ms"]]
        return x["cents"] == x["said"] and change is max(rows, key=lambda c: (c["starts"], c["entered"]))
    day = lambda ms: s.stamp(ms)[:10]

    def take(pool, test):
        rows = [x for x in pool if x["sale"]["id"] not in used and test(x)]
        if not rows:
            raise LookupError("no line for a report")
        line = r.pick(rows)
        used.add(line["sale"]["id"])
        used.add(line["sku"])
        return line

    def harmed(fault, test, wider=None):
        """A line that test is true for. wider: for a seed that has none, which then looks at an older one."""
        rows = lambda wanted: (lambda x: x["owed"] and x["fault"] == fault and x["sku"] not in used and wanted(x)
                               and all(fine(y) for y in x["sale"]["lines"] if y is not x))
        if wider is not None and not any(x["sale"]["id"] not in used and rows(test)(x) for x in lines):
            test = wider
        return take(lines, rows(test))

    twice = next((c for c in changes if c.get("fix") and c["day"] <= -6), None)  # for the statement nothing is wrong with
    if twice is None:
        raise LookupError("no correction in the week of the statement")
    used.add(twice["sku"])

    def clean(test):
        return take(lines, lambda x: x["sku"] not in used and test(x) and all(fine(y) for y in x["sale"]["lines"]))

    def paid(x):
        pieces = "%d g of %s" % (x["qty"], x["good"]["name"]) if x["change"]["per"] == "kg" else "%d x %s" % (
            x["qty"], x["good"]["name"])
        return "%s, sale %s on %s: paid %s for %s" % (town(x["sale"]), x["sale"]["id"], day(x["sale"]["ms"]), euro(x["cents"]),
                                                     pieces)

    def tag_said(x):
        change = x["msg"]["change"]
        if change["multi"] > 1:
            return "%d for %s" % (change["multi"], euro(change["multi_cents"]))
        return "%s%s" % (euro(change["cents"]), " a kilo" if change["per"] == "kg" else " each")

    recent = lambda x: x["day"] >= -7
    for _ in range(2):
        x = harmed("multi", recent)
        listed.append(("%s. The tag said %s." % (paid(x), tag_said(x)), "multi", x))
    for _ in range(2):
        x = harmed("hour", lambda x: x["day"] >= -4)
        listed.append(("%s. The tag said %s." % (paid(x), tag_said(x)), "hour", x))
    x = harmed("hour", lambda x: x["day"] >= -4 and x["sale"]["shop"] == "leiden",
               lambda x: x["day"] >= -8 and x["sale"]["shop"] == "leiden")
    listed.append(("Buying (%s): the price for %s that should start at 16:00 on %s was on the tags in Leiden when the doors "
                   "opened." % (x["change"]["buyer"], x["good"]["name"], day(x["sale"]["ms"])), "hour", x))
    def stuck(x):  # a tag that still shows the old price at the hand-out
        return tag_at(tags, x["sale"]["shop"], x["sku"], s.end) is x["msg"]

    if any(x["owed"] and x["fault"] == "ack" and x["sku"] not in used and x["sale"]["id"] not in used and stuck(x)
           and all(fine(y) for y in x["sale"]["lines"] if y is not x) for x in lines):
        x = harmed("ack", lambda x: x["day"] >= -6 and stuck(x), stuck)
        listed.append(("Shop %s: our tag for %s still shows %s, the lanes took %s for %d of them on %s (sale %s)." % (
            town(x["sale"]), x["good"]["name"], tag_said(x), euro(x["cents"]), x["qty"], day(x["sale"]["ms"]), x["sale"]["id"]),
            "ack", x))
    else:  # every tag that missed one has been told something since
        x = harmed("ack", lambda x: True)
        listed.append(("Shop %s: the lanes took %s for %d of %s on %s (sale %s), and our tag said %s." % (
            town(x["sale"]), euro(x["cents"]), x["qty"], x["good"]["name"], day(x["sale"]["ms"]), x["sale"]["id"], tag_said(x)),
            "ack", x))
    for _ in range(2):
        x = harmed("ack", lambda x: x["day"] >= -8, lambda x: True)
        listed.append(("%s. The tag said %s." % (paid(x), tag_said(x)), "ack", x))

    for _ in range(2):
        x = harmed("offer", lambda x: x["day"] >= -2, lambda x: True)
        listed.append(("%s. The tag said %s." % (paid(x), tag_said(x)), "offer", x))
    x = harmed("correct", recent)
    listed.append(("%s. The tag said %s." % (paid(x), tag_said(x)), "correct", x))
    x = harmed("correct", recent)
    fix = next(c for c in changes if c["sku"] == x["sku"] and c.get("fix"))
    listed.append(("Buying (%s): I put the price of %s right on %s, it is %s. A shopper in %s still paid %s on %s (sale %s)." % (
        fix["buyer"], x["good"]["name"], day(fix["entered"]), euro(fix["cents"]), town(x["sale"]),
        euro(x["change"]["cents"]) + " apiece", day(x["sale"]["ms"]), x["sale"]["id"]), "correct", x))

    # two shops that were booked more for a week than one price for a shop
    monday = -11
    doubled = sorted({e["shop"] for e in entries if e["day"] == monday + 7})
    if len(doubled) < 2:
        raise LookupError("no two shops charged a week early")
    for shop in r.pick([(a, b) for a in doubled for b in doubled if a < b]):
        total = sum(e["cents"] for e in entries if e["shop"] == shop and monday <= e["day"] <= monday + 7)
        listed.append(("Shop %s: the statement of the week of %s charges %s for price messages. That is above what the prices "
                       "we got that week come to." % (shop.capitalize(), s.day(monday), euro(total)), "week", None))

    # the ones with nothing behind them
    x = clean(lambda x: x["change"]["per"] == "kg" and x["qty"] < 260 and x["day"] >= KILO_DAY + 1)
    listed.append(("%s, one of them. The tag shows %s." % (paid(x), euro(x["change"]["cents"])), None, x))
    x = clean(lambda x: x["change"]["multi"] == 3 and x["qty"] == 2)
    listed.append(("%s. The tag said %s, so two should be %s." % (paid(x), tag_said(x), euro(
        x["change"]["multi_cents"] * 2 // 3)), None, x))

    def rose(x):
        change = x["change"]
        before = [c for c in changes if c["sku"] == x["sku"] and c["state"] == "ok" and c["starts"] < change["starts"]]
        return (x["good"]["group"] == "plain" and before and change["day"] == x["day"] and x["day"] >= -5 and x["msg"]["change"]
                is change and change["cents"] > max(before, key=lambda c: c["starts"])["cents"])

    x = clean(rose)
    old = max((c for c in changes if c["sku"] == x["sku"] and c["state"] == "ok" and c["starts"] < x["change"]["starts"]),
              key=lambda c: c["starts"])
    listed.append(("%s. It was %s the day before, and that is what should count." % (paid(x), euro(old["cents"])), None, x))
    x = clean(lambda x: x["change"].get("typo") and x["sale"]["ms"] < s.at(x["day"], "11:00") and x["msg"]["change"] is x["change"])
    listed.append(("%s. The next day the tag said less, so this was too much." % paid(x), None, x))
    x = clean(lambda x: x["change"]["per"] == "kg" and x["qty"] >= 300 and x["change"]["cents"] * x["qty"] % 1000 >= 500)
    listed.append(("%s. At %s a kilo my own count is %s." % (paid(x), euro(x["change"]["cents"]), euro(
        x["change"]["cents"] * x["qty"] // 1000)), None, x))
    listed.append(("Shop Amersfoort: our account has two price messages for %s, booked two days apart. We think we pay twice "
                   "for one price." % twice["name"], None, None))
    order = list(range(len(listed)))
    for n in range(len(order) - 1, 0, -1):
        k = r.between(0, n)
        order[n], order[k] = order[k], order[n]
    about = [x["sale"] for _, _, x in listed if x is not None]
    return [(listed[n][0], listed[n][1]) for n in order], about


def put_back_so_far(s, lines, about):
    """What the desk paid in cash and what support already put on its way to the card, before the hand-out."""
    r = s.stream("so far")
    taken = {sale["id"] for sale in about}
    pool = [x for x in lines if x["owed"] and x["sale"]["id"] not in taken and x["day"] <= -5 and x["fault"] not in ("ack", "offer")]
    r_big = [x for x in pool if x["owed"] >= 10]
    chosen = []
    kinds = ("correct", "hour", "multi")  # each has money on its way and money from the desk, where there is a line

    def pick(rows, fault=None):
        rows = [x for x in rows if x not in chosen]
        rows = [x for x in rows if x["fault"] == fault] or rows
        if not rows:
            raise LookupError("too few owed lines to settle some of them")
        chosen.append(r.pick(rows))
        return chosen[-1]

    number = s.stream("repay ids").between(3100, 3900)

    def repay(x, cents, made, sent):
        nonlocal number
        number += 1
        x["repays"].append(dict(id="RP-%d" % number, cents=cents, made=made, sent=sent))
        x["repaid"] += cents

    for _ in range(2):  # part of it only: the one who worked it out took the price of one piece too high
        x = pick(r_big)
        repay(x, x["owed"] - x["owed"] // 3, -4, -3)
    x = pick(r_big)
    repay(x, x["owed"] // 2, -1, None)
    for kind in kinds:
        x = pick(pool, kind)
        repay(x, x["owed"], -4, -3)
    x = pick(pool, "multi")
    repay(x, x["owed"], 0, None)
    for kind in kinds + (None, None):
        x = pick(pool, kind)
        x["desk"] = dict(cents=x["owed"], who=r.pick(("Sanne de Wit", "Joris Feenstra")), day=max(x["day"] + 1, -6))
        x["repaid"] += x["owed"]


def records(s, goods, changes, msgs, nights, tags, found, lines, left):
    """The stores as production has them at the hand-out, and the log lines of what made them."""
    price, till = s.store(CO, "label_prices"), s.store(CO, "label_till")
    batches, feed = s.store(SW, "label_batches"), s.store(SW, "label_feed")
    repays, books, scores = s.store(SW, "label_repays"), s.store(LS, "label_books"), s.store(LS, "label_scores")
    r = s.stream("times")
    for c in changes:
        row = (c["id"], c["sku"], c["name"], c["per"], c["cents"], c["multi"], c["multi_cents"], s.stamp(c["starts"]),
               s.stamp(c["entered"]))
        price.execute("INSERT INTO changes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", row + (c["buyer"], c["state"]))
        for store in (till, batches, feed):
            store.execute("INSERT INTO changes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", row + (c["state"],))
        marks = ["p-correct"] if c.get("typo") or c.get("fix") else []
        if any(change is c for _, _, _, change in left):
            marks = ["p-offer"]
        s.mark(c["id"], *marks)
        s.log("label-prices", "lp-1", c["entered"] + r.between(20, 400), "INFO", "entry",
              "price entered change=%s sku=%s cents=%d multi=%d starts=%s buyer=%s" % (
                  c["id"], c["sku"], c["cents"], c["multi"], s.stamp(c["starts"]), c["buyer"]), *marks)

    for shop in SHOPS:
        batches.execute("INSERT INTO shops VALUES (?, ?)", (shop, vendor_of(shop, 0)))
    shown = {}
    for m in msgs:
        c = m["change"]
        batches.execute("INSERT INTO sends VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            m["id"], m["shop"], c["sku"], c["id"], c["cents"], c["multi"], c["multi_cents"], s.stamp(m["show_from"]),
            s.stamp(m["sent"]), m["attempt"], m["state"], s.stamp(m["state_at"]) if m["state_at"] else None))
        marks = []
        if m.get("nak"):
            marks.append("p-ack")
        if c["starts"] % (24 * HOUR):
            marks.append("p-hour")
        s.mark(m["id"], *marks)
        for ms, component, text, kind in m["lines"]:
            own = marks if kind in ("out", "nak") or "p-ack" not in marks or " status=ACK" in text else []
            s.log("label-batches", "lb-1", ms, "INFO", component, text, *own, *(["nak-line"] if kind == "nak" else []))
        if m["state"] == "shown":
            key = (m["shop"], c["sku"])
            if key not in shown or m["state_at"] >= shown[key]["state_at"]:
                shown[key] = m
        books.execute("INSERT INTO feed VALUES (?, ?, ?, ?, ?, ?)", (
            m["id"], m["shop"], c["sku"], c["id"], m["attempts"], s.day(m["night"])))
        scores.execute("INSERT INTO feed VALUES (?, ?, ?)", (m["id"], m["shop"], s.day(m["night"])))
    stale = {(shop, change["sku"]) for _, _, shop, change in left}
    for (shop, sku), m in sorted(shown.items()):
        c = m["change"]
        if m.get("nak"):
            s.mark("%s %s" % (shop, sku), "p-ack")
        if (shop, sku) in stale:
            s.mark("%s %s" % (shop, sku), "p-offer")
        batches.execute("INSERT INTO labels VALUES (?, ?, ?, ?, ?, ?, ?)", (
            shop, sku, m["id"], c["cents"], c["multi"], c["multi_cents"], s.stamp(max(m["state_at"], m["show_from"]))))
    for ms, component, text in nights:
        s.log("label-batches", "lb-1", ms, "INFO", component, text)
    for ms, _, shop, change in left:
        s.log("label-batches", "lb-1", ms, "INFO", "send", "left out, the tag has it shop=%s sku=%s change=%s cents=%d" % (
            shop, change["sku"], change["id"], change["cents"]), "p-offer")
    s.sheet("failed", "msg\n" + "".join(m["id"] + "\n" for m in msgs if m.get("nak")))

    fixed = {c["sku"]: c["entered"] for c in changes if c.get("fix")}
    released = s.at(TOTAL_DAY, "10:15")
    for sale in found:
        host = "lt-%d" % (1 + sale["lane"])
        for n, x in enumerate(sale["lines"]):
            till.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                x["id"], sale["id"], sale["shop"], x["sku"], x["qty"], x["cents"], sale["payer"], s.stamp(sale["ms"]),
                x["repaid"]))
            marks = ["p-" + x["fault"], "harmed", "not-kilo"] if x["owed"] else []
            if x["owed"]:
                marks += ["early"] * (x["day"] < KILO_DAY) + ["early-till"] * (sale["ms"] < released)
            elif x["change"].get("typo") and sale["ms"] >= fixed[x["sku"]]:  # the first price, after it was put right
                marks = ["p-correct"]
            elif x["change"]["per"] == "kg" and x["cents"] == x["said"]:
                marks.append("kilo-fine")
            elif sale["ms"] >= released and x["cents"] == x["said"]:
                marks.append("till-fine")
            s.mark(x["id"], *marks)
            s.log("label-till", host, sale["ms"] + 20 + n * 3, "INFO", "ring",
                  "rung up line=%s sale=%s shop=%s sku=%s qty=%d cents=%d" % (
                      x["id"], sale["id"], sale["shop"], x["sku"], x["qty"], x["cents"]), *marks)
        if sale["ms"] >= s.at(TOTAL_DAY, "10:15"):
            s.log("label-till", host, sale["ms"] + 60, "INFO", "ring", "sale closed sale=%s lines=%d cents=%d" % (
                sale["id"], len(sale["lines"]), sum(x["cents"] for x in sale["lines"])))

    sent = {}
    for x in lines:
        first = None
        for p in x["repays"]:
            repays.execute("INSERT INTO repays VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                p["id"], x["id"], x["sale"]["shop"], x["sale"]["payer"], p["cents"], "open" if p["sent"] is None else "sent",
                s.day(p["made"]), None if p["sent"] is None else s.day(p["sent"]), first))
            first = first or p["id"]
            if p["sent"] is not None:
                sent.setdefault(p["sent"], []).append(p["cents"])
        if x["desk"]:
            repays.execute("INSERT INTO desk VALUES (?, ?, ?, ?)", (x["id"], x["desk"]["cents"], x["desk"]["who"],
                                                                    s.day(x["desk"]["day"])))
    for day in range(FIRST_SALE, 1):
        if weekday(day) in (1, 3):
            s.log("label-repays", "lr-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent repays=%d cents=%d" % (len(sent.get(day, [])), sum(sent.get(day, []))))
    for store in (price, till, batches, feed, repays, scores):
        store.commit()


def account(s, msgs):
    """The entries, statements and figures as the released night jobs make them."""
    books, scores, r = s.store(LS, "label_books"), s.store(LS, "label_scores"), s.stream("books")
    entries, number = [], s.stream("entry ids").between(70000, 74000)
    for day in range(FIRST_NIGHT + 1, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        made = sorted((m for m in msgs if m["night"] == day - 1), key=lambda m: m["id"])
        for m in made:
            number += 1
            ms += r.between(1, 5)
            ident = "BE-%d" % number
            books.execute("INSERT INTO entries VALUES (?, ?, 'price', ?, 2, ?, NULL)", (ident, m["shop"], m["id"], s.day(day)))
            entries.append(dict(id=ident, shop=m["shop"], cents=2, day=day))
            marks = ["p-week"] if day in (-11, -4) else []  # the closing days a statement took in
            s.mark(ident, *marks)
            s.log("label-books", "lk-1", ms, "INFO", "book", "entry booked entry=%s shop=%s ref=%s cents=2" % (
                ident, m["shop"], m["id"]), *marks)
        s.log("label-books", "lk-1", ms + 40, "INFO", "book", "booking finished day=%s entries=%d" % (s.day(day), len(made)))
        ms = s.at(day, "03:20") + r.between(300, 2000)
        for shop in sorted(SHOPS):
            count = sum(m["shop"] == shop for m in made)
            if count:
                scores.execute("INSERT INTO scores VALUES (?, ?, ?)", (s.day(day - 1), shop, count))
                s.log("label-scores", "ls-1", ms, "INFO", "count", "counted shop=%s day=%s messages=%d" % (
                    shop, s.day(day - 1), count))
    for monday in (-18, -11, -4):
        for shop in sorted(SHOPS):
            closing = monday > WEEK_DAY  # sent by the release that takes the closing day in
            cents = sum(e["cents"] for e in entries if e["shop"] == shop and monday - 7 <= e["day"] < monday + closing)
            marks = ["p-week"] if closing and any(e["shop"] == shop and e["day"] == monday for e in entries) else []
            ident = "SV-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            s.mark(ident, *marks)
            books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("label-books", "lk-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents), *marks)
    books.commit()
    scores.commit()
    return entries


def background(s):
    hosts = (("lp-1", "label-prices"), ("lt-1", "label-till"), ("lt-2", "label-till"), ("lb-1", "label-batches"),
             ("lr-1", "label-repays"), ("lk-1", "label-books"), ("ls-1", "label-scores"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for station, shop in enumerate(SHOPS):
            for tick in range(0, 24 * 60, 5):
                s.log("label-batches", "lb-1", s.at(day) + tick * MINUTE + station * 7000 + r.between(0, 4000), "INFO", "radio",
                      "station report shop=%s vendor=%s tags=%d in_reach=%d low_battery=%d" % (
                          shop, vendor_of(shop, day), 89, 89 - r.pick((0, 0, 0, 0, 1, 1, 2)), r.pick((0, 0, 0, 1, 2))))
        for _ in range(r.between(3, 8)):
            s.log("label-batches", "lb-1", s.at(day, "06:00") + r.between(0, 50000000), "WARN", "radio",
                  "station slow to answer shop=%s seconds=%d" % (r.pick(SHOPS), r.between(4, 30)))
        for _ in range(r.between(2, 6)):
            s.log("label-till", "lt-%d" % r.between(1, 2), s.at(day, "08:00") + r.between(0, 40000000), "WARN", "ring",
                  "card terminal asked again seconds=%d" % r.between(2, 20))


def tracker(s, listed):
    text = "\n".join("%d. %s" % (n, line) for n, (line, _) in enumerate(listed, 1))
    s.ticket(2700, "bug", "open", s.at(-2, "09:10"), "Tags and lanes do not agree",
             "Shoppers, shops and buyers. I put them all down here so that nothing gets lost.\n\n" + text,
             [("Joris Feenstra", s.at(-2, "11:30"),
               "This is the fruit. Since last week it is sold by the kilo and people still take the tag for a price apiece."),
              ("Sanne de Wit", s.at(-1, "10:05"),
               "To me it is the lanes: they got 1.3.0 on Tuesday, and since then my desk is full."),
              ("Sanne de Wit", s.at(-1, "16:50"),
               "%d now. I doubt they are all the same thing, and some may be nothing at all, so I would like to know for each what "
               "it was. What the desk paid in cash is in `desk`, and a few are on their way to the card already." % len(listed))],
             links=(2705, 2707))
    s.ticket(2701, "task", "done", s.at(-19, "10:00"), "Buyers can give a price an hour",
             "Until now every price started at midnight. For bread and fresh food the buyers want to lower it at 16:00, Monday to "
             "Thursday, and put it back the next midnight. The list takes a start with an hour already.",
             [("Daan Roelofs", s.at(-12, "15:40"), "Entered the first ones, they are for tomorrow.")])
    s.ticket(2702, "task", "done", s.at(-27, "14:10"), "Hengelo and Zeist get tags of pricecast",
             "Their old tags are at the end of their life. The new gateway answers `ACK` when it has a message, and later `DONE` "
             "when the tag shows it or `NAK` when it could not write the tag.",
             [("Mirela Dobre", s.at(-12, "09:00"), "Both shops are on the new tags from tonight on, with what the old ones showed.")])
    s.ticket(2703, "task", "done", s.at(-9, "11:45"), "Tags get messages they do not need",
             "Each message costs a tag some battery and the shop two cents. A message that would not change a tag need not go out.",
             [("Sander Kuipers", s.at(-6, "10:40"), "Out with 1.4.0. The night send looks at what the tag was told before.")])
    s.ticket(2704, "task", "done", s.at(-14, "13:20"), "Multi-buys in threes",
             "Marketing wants 3 for 2.00 and the like next to the twos we have. Nothing to build, the list and the lanes can do it.",
             [("Yasmin Peet", s.at(-9, "16:00"), "The first threes are in for this week."),
              ("Yasmin Peet", s.at(-5, "09:20"), "Marketing ends this round of offers in the coming days. I have put the ends in.")])
    s.ticket(2705, "task", "done", s.at(-13, "09:30"), "Fruit and onions go by the kilo",
             "From next week they are weighed. The tags say a price a kilo, the lanes get the grams from the scale.",
             [("Femke Oost", s.at(-6, "08:15"), "Changed over today.")])
    s.ticket(2706, "task", "done", s.at(-15, "15:05"), "New tool for the buyers",
             "In the new tool nothing is withdrawn any more. A price that was entered wrong is entered again with the same start, "
             "and the one entered last is the price.",
             [("Femke Oost", s.at(-7, "10:30"), "In use since this morning.")])
    s.ticket(2707, "task", "open", s.at(-4, "11:00"), "Tag prices in the quarterly figures",
             "On %s I take the repayments and the accounts of the shops out of the stores as they stand then, and support goes "
             "round the shops to check the tags. What a shopper still has to get back, what a shop was charged too much and a tag "
             "that shows another price than the one that holds all end up in the figures that way." % s.day(5),
             links=(2700,))
    s.ticket(2708, "task", "open", s.at(-6, "14:30"), "Shelf prices in the app",
             "The first shop switches the app on on %s. A customer has to see there what the shelf of that shop shows, the "
             "afternoon prices (HB-2701) included." % s.day(4),
             [("Sander Kuipers", s.at(-2, "13:10"), "The build runs on staging. I have not looked at it since the hours came.")],
             links=(2701,))
    s.ticket(2709, "task", "done", s.on("2026-01-20T09:20"), "Do the tags need a send during the day?",
             "The gateway could take messages at any hour. Do we need that?",
             [("Sander Kuipers", s.on("2026-01-20T11:00"),
               "No. Prices change at midnight and only then, so the night send has it all."),
              ("Mirela Dobre", s.on("2026-02-02T09:40"),
               "Station of Deventer has been slow to answer all morning. The tags behind the freezers report low batteries often, "
               "three on the round of today."),
              ("Sander Kuipers", s.on("2026-02-02T15:10"),
               "Slow answers are the station retrying a tag that is out of reach for a moment, mostly while a cage stands in front "
               "of it. A low battery shows in the station report weeks before the tag stops. The shop changes the cell, nothing to "
               "do on our side."),
              ("Mirela Dobre", s.on("2026-02-09T10:05"),
               "Cells changed in Deventer. I will ask the shops to look at the station report on Mondays.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        if prod is not None:
            s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("label-prices", CO, "1.0.0", PRICES, "Mirela Dobre", -53, -51)
    out("label-till", CO, "1.0.0", LANES, "Mirela Dobre", -52, -50)
    out("label-batches", SW, "1.0.0", SENDS, "Sander Kuipers", -50, -48)
    out("label-repays", SW, "1.0.0", REPAYS, "Sander Kuipers", -48, -46)
    out("label-books", LS, "1.0.0", BOOKS, "Noor Haddou", -46, -45)
    out("label-scores", LS, "1.0.0", SCORES, "Noor Haddou", -45, -44)
    out("label-till", CO, "1.1.0", MULTI, "Mirela Dobre", -27, -25)
    out("label-batches", SW, "1.1.0", EVENING, "Sander Kuipers", -26, -24)
    out("label-till", CO, "1.2.0", ONE_READ, "Mirela Dobre", -21, -20)
    out("label-batches", SW, "1.2.0", VENDOR, "Sander Kuipers", -15, -14)
    out("label-books", LS, "1.1.0", WEEK, "Noor Haddou", WEEK_DAY - 1, WEEK_DAY)
    out("label-batches", SW, "1.3.0", AGAIN, "Sander Kuipers", -13, AGAIN_DAY)
    out("label-batches", SW, "1.4.0", SKIP, "Sander Kuipers", SKIP_DAY - 1, SKIP_DAY)
    out("label-prices", CO, "1.1.0", TOOL, "Mirela Dobre", -8, -7)
    out("label-till", CO, "1.3.0", TOTAL, "Mirela Dobre", -6, TOTAL_DAY, "till-release")
    out("label-feed", SW, "1.0.0", APP, "Sander Kuipers", -2, None)


def build(s):
    goods = goods_of(s)
    changes = price_list(s, goods)
    msgs, nights, tags, left = night_work(s, goods, changes)
    found, lines = sales(s, goods, changes, tags)
    entries = account(s, msgs)
    listed, about = reports(s, goods, changes, tags, found, lines, msgs, entries)
    put_back_so_far(s, lines, about)
    records(s, goods, changes, msgs, nights, tags, found, lines, left)
    background(s)
    tracker(s, listed)
    releases(s)

    first = lambda name: min(x["day"] for x in lines if x["owed"] and x["fault"] == name)
    days = lambda *found: tuple(dict.fromkeys(s.day(day) for day in found))
    missed = min(m["night"] for m in msgs if m.get("nak"))
    skipped = min(night for _, night, _, _ in left)
    held = min(m["night"] for m in msgs if m["change"]["starts"] % (24 * HOUR))
    kept = min(x["day"] for x in lines if x["change"].get("typo") and x["sale"]["ms"] >= next(
        c["entered"] for c in changes if c.get("fix") and c["sku"] == x["sku"]))
    s.fault("multi", (CO, MULTI, [_PRICE]), days(first("multi")), ("p-multi",))
    s.fault("hour", (SW, EVENING, [_SEND]), days(held, first("hour")), ("p-hour",))
    s.fault("ack", (SW, VENDOR, [_ACKS]), days(missed, first("ack")), ("p-ack",))
    s.fault("offer", (SW, SKIP, [_SEND]), days(skipped, first("offer")), ("p-offer",))
    s.fault("correct", [(CO, ONE_READ, [_PRICE, _RING]), (CO, TOOL, ["docs/label_prices.md"])], days(kept, first("correct")),
            ("p-correct",))
    s.fault("week", (LS, WEEK, [_STMT]), days(-11), ("p-week",))
    s.lead("kilo", "fruit and onions sold by the kilo, HB-2705", r"kilo|per kg|weigh|2705|fruit", ["early", "kilo-fine", "not-kilo"])
    s.lead("release", "release 1.3.0 of the checkout lanes", r"1\.3\.0|total for each sale|(lane|till|checkout)[^|]{0,20}release",
           ["early-till", "till-release", "till-fine"])
    s.neighbour(SW, APP)
    for number, (_, behind) in enumerate(listed, 1):
        s.report(number, behind)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_LATER = "money given back later, at the desk or by the bank: the lane had taken too much before it"
_TAG = "what a label says since then is what the repair writes over, from a message the tag had shown; no record was wrong"
_BEFORE = "a message, or the price in it, that the tag went on showing from before the one it missed"
NOT_SINCE = {
    "ack": {-19: _BEFORE, -18: _BEFORE, -16: _BEFORE, -15: _BEFORE, -11: _BEFORE},
    "correct": {-9: _TAG, -8: "the entry that is put right later: until then it was the price", -5: _LATER, -4: _LATER, -3: _LATER},
    "hour": {-9: _TAG, -6: _LATER, -4: _LATER, -3: _LATER, -1: "a count of messages of a later day"},
    "multi": {-6: _LATER, -4: _LATER},
    "offer": {-9: _TAG},
    "week": {-18: "the week column of the statement that was sent on day -11: it was wrong from the day it was sent",
             -12: "the night a message went out, rightly; its entry was booked the Monday and counted then", -9: _TAG},
}
