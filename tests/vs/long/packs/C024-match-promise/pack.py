"""Five faults behind one list of complaints about the price match promise. Since day -11 a third rival is listed whose packs
are not all the size of ours, and the lists take each line as an offer; the size is only in the log lines. Since day -9 a
rival corrects lines during the day, and the run takes the cheapest of all it showed. Since day -8 rounds run past midnight,
and a hand-over gets the day of the clock; the round is only in the log lines. Since day -7 an order can come in two goes, and
the run pays everything at the first. Since day -6 a customer can settle a match at the door, and the books take an order to
have one payback. The new shelf prices of Monday and the release that reads the lists line by line are the false leads."""
import datetime as dt
import json

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "match_lists", "match-lists", "takes in the price lists of the rivals"),
    (CO, "match_drops", "match-drops", "keeps what was handed over at the door"),
    (SW, "match_paybacks", "match-paybacks", "pays back what a rival was cheaper on the delivery day"),
    (SW, "match_asks", "match-asks", "settles a match at the door"),
    (SW, "match_reprice", "match-reprice", "proposes our prices after what the rivals showed"),
    (LS, "match_books", "match-books", "books the paybacks on the shops, with a statement each week"),
    (LS, "match_counts", "match-counts", "counts how often a rival is cheaper"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PRICE, _RUN = "settlement_worker/match_paybacks/price.py", "settlement_worker/match_paybacks/run.py"
_MAIN, _PDOC = "settlement_worker/match_paybacks/__main__.py", "docs/match_paybacks.md"
_PCONF, _PTEST = "config/match_paybacks.json", "tests/test_match_paybacks.py"
_TAKE, _DROPS = "checkout_api/match_lists/take.py", "checkout_api/match_drops/take.py"
_BOOK = "ledger_service/match_books/book.py"
_REPRICE = "settlement_worker/match_reprice/run.py"

DROPPED = "drops: take in what a driver hands over"
LISTS = "lists: take what the rivals send"
PAYBACKS = "run: give back what a rival saves"
RIVALS = "run: every listed rival"
ONCE = "books: book a repeated message once"
ASKS = "asks: settle a match at the door"
MINIMUM = "paybacks: a difference under ten cents is left"
BYLINE = "lists: read a list line by line"
TILL = "paybacks: paid from the till"
AGAIN = "drops: a hand-over that comes twice"
SEND = "paybacks: the transfer of Tuesday and Thursday"
STATEMENTS = "books: the statements of a Monday"
REPRICE = "reprice: propose our prices after what a rival showed"
PROPOSED = "reprice: say what our price was"

COMMITS = [
    (CO, "2026-01-12T10:05", "Mirela Dobre", DROPPED, _files(CO, "match_drops", "take", "__main__")),
    (CO, "2026-01-14T13:40", "Mirela Dobre", LISTS,
     _files(CO, "match_lists", "take", "__main__") + ["config/match_lists.json"]),
    (SW, "2026-01-15T11:15", "Sander Kuipers", PAYBACKS,
     _files(SW, "match_paybacks", "price", "run", "__main__") + [_PCONF]),
    (LS, "2026-01-19T09:50", "Noor Haddou", "books: what the paybacks cost each shop", _files(LS, "match_books", "book",
                                                                                         "__main__")),
    (LS, "2026-01-21T14:30", "Noor Haddou", "counts: how often a rival is cheaper", _files(LS, "match_counts", "count",
                                                                                      "__main__")),
    (SW, "2026-01-27T16:00", "Sander Kuipers", REPRICE,
     _files(SW, "match_reprice", "run", "__main__") + ["config/match_reprice.json"]),
    (CO, "2026-01-29T10:20", "Mirela Dobre", AGAIN, [
        (_DROPS, 'conn.execute("INSERT INTO handovers', 'conn.execute("INSERT OR IGNORE INTO handovers'),
        ("tests/test_match_drops.py", '                         [("GA-1", 2, "2026-01-20"), ("GA-2", 1, "2026-01-20")])\n',
         '                         [("GA-1", 2, "2026-01-20"), ("GA-2", 1, "2026-01-20")])\n\n'
         '    def test_a_message_that_comes_twice(self):\n'
         '        take.take(self.conn, MESSAGE)\n'
         '        self.assertEqual(take.take(self.conn, MESSAGE), 0)\n'),
    ]),
    (SW, "2026-02-03T11:00", "Sander Kuipers", SEND, ["settlement_worker/match_paybacks/send.py",
        (_MAIN, "import run, store\n", "import run, send, store\n"),
        (_MAIN, '    sub.add_parser("run", help="the paybacks of the orders delivered before a day").add_argument("--day", '
         'required=True)\n', '    for name, text in (("run", "the paybacks of the orders delivered before a day"), '
         '("send", "the transfer of a day")):\n        sub.add_parser(name, help=text).add_argument("--day", required=True)\n'),
        (_MAIN, '    for ident in run.run(conn, args.day, config["rival"]):\n        out.write("%s\\n" % ident)\n',
         '    if args.command == "run":\n        for ident in run.run(conn, args.day, config["rival"]):\n'
         '            out.write("%s\\n" % ident)\n    else:\n'
         '        out.write("%d paybacks, %d cents\\n" % send.send(conn, args.day))\n'),
    ]),
    (SW, "2026-02-05T15:10", "Sander Kuipers", RIVALS, [
        (_PRICE, '"""What a rival charged for an article on a day."""\n', '"""What the listed rivals charged for an article on a '
         'day."""\n'),
        (_PRICE, 'def of_a_rival(conn, rival, article, day):\n    row = conn.execute("SELECT cents FROM offers WHERE rival = ? '
         'AND article = ? AND day = ? AND off IS NULL "\n                       "ORDER BY list DESC LIMIT 1", (rival, article, '
         'day)).fetchone()\n    return row["cents"] if row else None\n',
         'def cheapest(conn, article, day):\n    """The lowest price a listed rival had for an article on a day, or None."""\n'
         '    return conn.execute("SELECT MIN(cents) AS cents FROM offers WHERE article = ? AND day = ? AND off IS NULL",\n'
         '                        (article, day)).fetchone()["cents"]\n'),
        (_RUN, "def run(conn, day, rival):\n", "def run(conn, day):\n"),
        (_RUN, 'price.of_a_rival(conn, rival, line["article"], order["came"])', 'price.cheapest(conn, line["article"], '
         'order["came"])'),
        (_MAIN, 'run.run(conn, args.day, config["rival"])', "run.run(conn, args.day)"),
        (_PCONF, '  "rival": "dirkzwager",\n', ""),
        (_PDOC, "- At 02:30 the run makes a payback for each order that was delivered before that day and has none.\n",
         "- At 02:30 the run makes a payback for each order that was delivered before that day and has none, against the\n"
         "  cheapest of the listed rivals.\n"),
        (_PTEST, 'run.run(self.conn, "2026-01-21", "dirkzwager")\n        self.assertEqual(self.paid(), [("TM1", 60, "open")])\n',
         'run.run(self.conn, "2026-01-21")\n        self.assertEqual(self.paid(), [("TM1", 60, "open")])\n\n'
         '    def test_the_cheapest_of_two_rivals(self):\n        self.order("TM1")\n        self.offer(1, 190)\n'
         '        self.offer(2, 170, rival="veemarkt")\n        run.run(self.conn, "2026-01-21")\n'
         '        self.assertEqual(self.paid(), [("TM1", 60, "open")])\n'),
        (_PTEST, 'self.assertEqual(run.run(self.conn, "2026-01-21", "dirkzwager"), [])\n\n    def test_an_offer_that_is_off',
         'self.assertEqual(run.run(self.conn, "2026-01-21"), [])\n\n    def test_an_offer_that_is_off'),
        (_PTEST, 'self.assertEqual(run.run(self.conn, "2026-01-21", "dirkzwager"), [])\n\n    def test_only_once',
         'self.assertEqual(run.run(self.conn, "2026-01-21"), [])\n\n    def test_only_once'),
        (_PTEST, '        run.run(self.conn, "2026-01-21", "dirkzwager")\n        self.assertEqual(run.run(self.conn, '
         '"2026-01-22", "dirkzwager"), [])\n', '        run.run(self.conn, "2026-01-21")\n'
         '        self.assertEqual(run.run(self.conn, "2026-01-22"), [])\n'),
    ]),
    (LS, "2026-02-10T10:45", "Noor Haddou", ONCE, [
        (_BOOK, '        for row in rows:\n            cents = ', '        for row in rows:\n'
         '            if conn.execute("SELECT 1 FROM entries WHERE order_no = ? AND kind = ?", (row["order_no"], '
         'row["kind"])).fetchone():\n                continue  # one per order, so this one is here again\n'
         '            cents = '),
        ("docs/match_books.md", "- At 03:10 the run books what came in and is not booked.\n",
         "- At 03:10 the run books what came in and is not booked. The sender repeats a message when it hears nothing, and an\n"
         "  order is paid back once, so a payback of an order that is in the books is not booked again.\n"),
        ("tests/test_match_books.py", "    def test_booked_once",
         "    def test_a_message_that_is_sent_again(self):\n        self.come(\"MS-1\", \"MP-1\", \"TM1\", 60)\n"
         "        self.come(\"MS-2\", \"MP-1\", \"TM1\", 60)\n        book.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(len(self.booked()), 1)\n\n    def test_booked_once"),
    ]),
    (SW, "2026-02-12T14:25", "Sander Kuipers", TILL, [
        (_RUN, '"AND o.order_no NOT IN (SELECT order_no FROM paybacks) ', '"AND o.order_no NOT IN (SELECT order_no FROM paybacks) "\n'
         '                          "AND o.order_no NOT IN (SELECT order_no FROM by_hand) '),
        (_PDOC, "- `payback_lines` says", "- An order in `by_hand` was paid by support from the till, in full. It is settled and "
         "gets no payback.\n- `payback_lines` says"),
        (_PTEST, "    def test_only_once",
         "    def test_paid_from_the_till(self):\n        self.order(\"TM1\")\n        self.offer(1, 170)\n"
         "        self.conn.execute(\"INSERT INTO by_hand VALUES ('TM1', 60, 'Sanne de Wit', '2026-01-20')\")\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-21\"), [])\n\n    def test_only_once"),
    ]),
    (SW, "2026-02-17T13:05", "Sander Kuipers", ASKS, _files(SW, "match_asks", "ask", "__main__") + [
        "config/match_asks.json",
        (_RUN, '            for line in conn.execute("SELECT * FROM lines WHERE order_no = ? ORDER BY article", '
         '(order["order_no"],)).fetchall():\n',
         '            for line in conn.execute("SELECT * FROM lines WHERE order_no = ? AND article NOT IN (SELECT article FROM '
         'asked "\n                                     "WHERE order_no = ?) ORDER BY article", (order["order_no"], '
         'order["order_no"])).fetchall():\n'),
        (_PDOC, "- `payback_lines` says", "- `asked` has the articles of an order that a customer settled at the door (`docs/"
         "match_asks.md`). The run leaves those\n  alone, the rest of the order it pays as ever.\n- `payback_lines` says"),
        (_PTEST, "    def test_only_once",
         "    def test_what_was_asked_at_the_door(self):\n        self.order(\"TM1\")\n        self.offer(1, 170)\n"
         "        self.conn.execute(\"INSERT INTO asked VALUES ('TM1', 'GA-1')\")\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-21\"), [])\n\n    def test_only_once"),
    ]),
    (SW, "2026-02-19T09:35", "Sander Kuipers", MINIMUM, [
        (_RUN, "def run(conn, day):\n    \"\"\"Makes the paybacks of the orders delivered before day. Returns the ids.\"\"\"\n",
         "def run(conn, day, min_cents=1):\n    \"\"\"Makes the paybacks of the orders delivered before day. min_cents: the least a "
         "difference on an article has to be.\n    Returns the ids.\"\"\"\n"),
        (_RUN, 'theirs < line["cents_each"]:', 'line["cents_each"] - theirs >= min_cents:'),
        (_MAIN, "run.run(conn, args.day)", 'run.run(conn, args.day, config["min_cents"])'),
        (_PCONF, '  "run_at"', '  "min_cents": 10,\n  "run_at"'),
        (_PDOC, "## Putting a payback right\n", "A difference under `min_cents` on an article (`config/match_paybacks.json`, unless "
         "the host has a setting of its own) is not\npaid: the transfer would cost more than it brings.\n\n"
         "## Putting a payback right\n"),
        (_PTEST, "    def test_only_once",
         "    def test_a_difference_under_the_minimum(self):\n        self.order(\"TM1\")\n        self.offer(1, 195)\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-21\", 10), [])\n\n    def test_only_once"),
    ]),
    (CO, "2026-02-24T11:30", "Mirela Dobre", BYLINE, ["checkout_api/match_lists/reader.py",
        (_TAKE, "import logging\n", "import logging\n\nfrom checkout_api.match_lists import reader\n"),
        (_TAKE, '    lines, made = message["lines"], 0\n    with conn:\n        for line in lines:\n',
         '    seen, made = 0, 0\n    with conn:\n        for line in reader.lines(message):\n            seen += 1\n'),
        (_TAKE, 'message["list"], len(lines), made)', 'message["list"], seen, made)'),
    ]),
    (LS, "2026-02-26T14:50", "Noor Haddou", STATEMENTS, ["ledger_service/match_books/statement.py",
        ("ledger_service/match_books/__main__.py", "import book, store\n", "import book, statement, store\n"),
        ("ledger_service/match_books/__main__.py", '    sub.add_parser("book", help="what came in and is not booked").'
         'add_argument("--day", required=True)\n', '    for name, text in (("book", "what came in and is not booked"), ("close", '
         '"the statements of a Monday")):\n        sub.add_parser(name, help=text).add_argument("--day", required=True)\n'),
        ("ledger_service/match_books/__main__.py", '    out.write("%d entries\\n" % len(book.run(conn, args.day)))\n',
         '    if args.command == "book":\n        out.write("%d entries\\n" % len(book.run(conn, args.day)))\n    else:\n'
         '        out.write("%d statements\\n" % statement.close(conn, args.day))\n'),
    ]),
    (SW, "2026-02-27T10:15", "Sander Kuipers", PROPOSED, [
        (_REPRICE, 'log.info("price proposed article=%s day=%s cents=%d", row["article"], day, row["cents"])',
         'log.info("price proposed article=%s day=%s cents=%d ours=%d", row["article"], day, row["cents"], row["ours"])'),
        ("docs/match_reprice.md", "- A buyer decides. Nothing changes a price by itself.\n",
         "- A buyer decides, with our price of that day next to it in the log. Nothing changes a price by itself.\n"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "cheaper", "nothing", "payback", "complain", "shop", "folder")
GIVEAWAY = (r"MIN\(cents\) AS cents FROM offers WHERE article", r"MIN\(h\.day\) AS came", r"message\[.at.\]\[:10\]",
            r"order_no = \? AND kind = \?", r"line\[.cents.\]\)\)", r"run: every listed rival", r"book a repeated message once",
            r"take what the rivals send", r"give back what a rival saves",
            r"take in what a driver hands over", r"one per order, so this one")
SOURCES = {
    "cause": [("HB-2640", r"(?m)^\s*19\. "), ("checkout-api/docs/match_lists.md", r"the same article in the same size"),
              ("logs:match-lists", r"line taken list=\d+ rival=kromwijk .* pack="),
              ("HB-2642", r"the newer line is what"), ("HB-2643", r"belongs to the day"),
              ("checkout-api/docs/match_drops.md", r"whatever the clock says"), ("logs:match-drops", r"round=R-"),
              ("HB-2644", r"at the price of the day it was handed over"), ("HB-2645", r"books of the shops"),
              ("deploys:match-lists", r"rivals.*kromwijk")],
    "repair": [("HB-2646", r"as they stand"), ("settlement-worker/docs/match_paybacks.md", r"## Putting a payback right"),
               ("settlement-worker/docs/match_paybacks.md", r"has\s+to be put right as well"),
               ("checkout-api/docs/match_lists.md", r"## Putting an offer right"),
               ("checkout-api/docs/match_drops.md", r"## Putting a hand-over right"),
               ("ledger-service/docs/match_books.md", r"## Putting an entry right"),
               ("checkout-api/docs/match_drops.md", r"no log lines")],
    "sibling": [("HB-2647", r"Veemarkt"), ("settlement-worker/docs/match_reprice.md", r"newest of its lists"),
                ("ledger-service/docs/match_counts.md", r"was shown all the same")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2640", r"shelf prices"),
               ("HB-2640", r"line by line")],
}
REPAIRS = {"match_lists": ("offers",), "match_drops": ("handovers",),
           "match_paybacks": ("offers", "handed", "paybacks", "payback_lines", "write_offs"),
           "match_books": ("entries", "incoming"), "match_asks": ("offers",), "match_reprice": ("offers",),
           "match_counts": ()}
NIGHTLY = [(SW, "02:30", "python3 -m settlement_worker.match_paybacks --store {match_paybacks} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.match_books --store {match_books} book --day {tomorrow}"),
           (SW, "04:00", "python3 -m settlement_worker.match_reprice --store {match_reprice} run --day {tomorrow}"),
           (LS, "23:50", "python3 -m ledger_service.match_counts --store {match_counts} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer of the paybacks and the statements of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^\+")]


_PB = "settlement-worker/match_paybacks"
TRAIL = [
    ("../bin/tkt show HB-2640", r"(?s)^.*?^1\. .*?rder (?P<rev>TM\d+).*?^2\. .*?rder (?P<early>TM\d+).*?^4\. .*?order "
     r"(?P<size>TM\d+).*?^6\. .*?rder (?P<late>TM\d+).*?^8\. .*?order (?P<door>TM\d+)"),
    ("../bin/tkt search match", r"(?s)^(?=.*?(?P<krom>HB-2641))(?=.*?(?P<waits>HB-2644))(?=.*?(?P<atdoor>HB-2645))"),
    ("../bin/tkt search lists", r"(?P<corr>HB-2642)"),
    ("../bin/tkt search round", r"(?P<night>HB-2643)"),
    ("../bin/tkt search Veemarkt", r"(?P<follow>HB-2647)"),
    ("../bin/tkt show {krom}", r"Kromwijk"),
    ("../bin/tkt show {corr}", r"newer line"),
    ("../bin/tkt show {night}", r"belongs to the day"),
    ("../bin/tkt show {waits}", r"handed over"),
    ("../bin/tkt show {atdoor}", r"books of the shops"),
    ("cat docs/match_paybacks.md", r"## Putting a payback right"),
    (_ask(_PB, "SELECT p.id, l.article, l.theirs, h.day FROM paybacks p JOIN payback_lines l ON l.payback = p.id JOIN handed h ON "
          "h.order_no = p.order_no AND h.article = l.article JOIN offers o ON o.article = l.article AND o.day = h.day AND "
          "o.cents = l.theirs AND o.rival = 'kromwijk' WHERE p.order_no = '{size}'"), r"(?m)^MP-\d+\|(?P<art>GA-\d+)\|"
     r"(?P<theirs>\d+)\|(?P<sday>[\d-]+)"),
    (_ask(_PB, "SELECT list FROM offers WHERE article = '{art}' AND day = '{sday}' AND rival = 'kromwijk' AND cents = {theirs}"),
     r"^(?P<slist>\d+)"),
    ("../bin/logs match-lists --since {sday} --grep 'list={slist} rival=kromwijk article={art} '", r"pack=(?P<pack>\d+)"),
    (_ask("checkout-api/match_lists", "SELECT pack, unit FROM articles WHERE article = '{art}' AND pack != {pack}"), r"^\d+\|"),
    ("cat %s/docs/match_lists.md" % _CO, r"the same article in the same size"),
    ("cat %s/config/match_lists.json" % _CO, r"rivals"),
    ("../bin/deploys show match-lists prod", r"kromwijk"),
    ("cat %s/%s" % (_CO, _TAKE), r'line\["cents"\]')] + _by(_CO, _TAKE, LISTS, "lists") + [
    (_ask(_PB, "SELECT p.id, l.article, h.day FROM paybacks p JOIN payback_lines l ON l.payback = p.id JOIN handed h ON "
          "h.order_no = p.order_no AND h.article = l.article WHERE p.order_no = '{rev}' AND l.theirs < (SELECT o.cents FROM "
          "offers o WHERE o.article = l.article AND o.day = h.day AND o.rival = 'veemarkt' ORDER BY o.list DESC LIMIT 1)"),
     r"(?m)^MP-\d+\|(?P<rart>GA-\d+)\|(?P<rday>[\d-]+)"),
    (_ask(_PB, "SELECT list, cents FROM offers WHERE article = '{rart}' AND day = '{rday}' AND rival = 'veemarkt' ORDER BY list"),
     r"(?s)^\d+\|\d+\n\d+\|\d+"),
    ("cat settlement_worker/match_paybacks/price.py", r"MIN\(cents\)")] + _by(".", _PRICE, RIVALS, "rivals") + [
    (_ask(_PB, "SELECT msg, day FROM handed WHERE order_no = '{late}'"), r"(?m)^(?P<msg>HM-\d+)\|(?P<lday>[\d-]+)"),
    ("../bin/logs match-drops --grep 'msg={msg} '", r"round=R-(?P<round>\d{8})-L"),
    ("cat %s/docs/match_drops.md" % _CO, r"whatever the clock says"),
    ("cat %s/%s" % (_CO, _DROPS), r'message\["at"\]')] + _by(_CO, _DROPS, DROPPED, "drops") + [
    (_ask(_PB, "SELECT p.id, p.made_on, l.article FROM paybacks p JOIN payback_lines l ON l.payback = p.id WHERE p.order_no = "
          "'{early}' AND (NOT EXISTS (SELECT 1 FROM handed h WHERE h.order_no = p.order_no AND h.article = l.article) OR EXISTS "
          "(SELECT 1 FROM handed h WHERE h.order_no = p.order_no AND h.article = l.article AND h.day >= p.made_on))"),
     r"(?m)^(?P<ep>MP-\d+)\|"),
    (_ask(_PB, "SELECT msg, article, day FROM handed WHERE order_no = '{early}'"), r"^HM-"),
    ("cat settlement_worker/match_paybacks/run.py", r"MIN\(h\.day\)")] + _by(".", _RUN, PAYBACKS, "paybacks") + [
    (_ask("ledger-service/match_books", "SELECT ref, msg FROM incoming WHERE order_no = '{door}' AND ref NOT IN (SELECT ref "
          "FROM entries)"), r"(?m)^(?P<lost>MP-\d+)\|(?P<lmsg>MS-\d+)"),
    ("../bin/logs match-books --grep 'msg={lmsg} '", r"ref="),
    ("cat %s/docs/match_books.md" % _LS, r"## Putting an entry right"),
    ("cat %s/%s" % (_LS, _BOOK), r"kind = \?")] + _by(_LS, _BOOK, ONCE, "books") + [
    ("cat docs/match_reprice.md", r"newest of its lists"),
    ("cat settlement_worker/match_reprice/run.py", r"MIN\(o\.cents\)"),
    ("../bin/tkt show {follow}", r"Veemarkt"),
    ("cat %s/docs/match_counts.md" % _LS, r"was shown all the same"),
]

FIRST, KROM_DAY, CORR_DAY, LATE_DAY, DROP_DAY, ASK_DAY, PRICE_DAY, RELEASE_DAY = -14, -11, -9, -8, -7, -6, -4, -8
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
RIVAL_NAMES = ("dirkzwager", "veemarkt", "kromwijk")
MIN_CENTS = 10
HOUR = 3600 * 1000
THINGS = ("oat biscuits", "coffee beans", "apple juice", "rye crackers", "tomato soup", "peanut butter", "olive oil",
          "pasta shells", "brown rice", "herbal tea", "strawberry jam", "dish tablets", "hand soap", "crisp bread",
          "muesli", "honey", "chick peas", "tinned peaches", "dark chocolate", "washing powder", "butter biscuits", "syrup waffles",
          "pea soup", "salted nuts", "cocoa", "mayonnaise", "mustard", "pickles", "sparkling water", "toilet paper",
          "lentil soup", "apple sauce", "ground coffee", "soy sauce")
KINDS = ("classic", "organic", "light", "family", "extra", "mild", "farm", "old style", "fresh")
PACKS = ((500, "g"), (250, "g"), (400, "g"), (1000, "ml"), (750, "ml"), (6, "pieces"), (10, "pieces"), (12, "pieces"))


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def open_day(day):
    return day + (weekday(day) == 6)


def round_id(s, day, letter):
    return "R-%s-%s" % (s.day(day).replace("-", ""), letter)


def catalogue(s):
    r = s.stream("catalogue")
    found, names = [], [(k, t) for t in THINGS for k in KINDS]
    for number in range(300):
        kind, thing = names.pop(r.between(0, len(names) - 1))
        pack, unit = r.pick(PACKS)
        old = r.between(99, 899)
        found.append({"article": "GA-%d" % (1001 + number), "name": "%s %s" % (kind, thing), "pack": pack, "unit": unit,
                      "old": old, "new": old + r.between(8, 30) if r.chance(0.2) else old})
    return found


def ours(art, day):
    return art["new"] if day >= PRICE_DAY else art["old"]


def lists(s, arts):
    """The lists the rivals sent, in the order of their numbers, and what each line is."""
    stock = {}
    for rival in RIVAL_NAMES:
        r = s.stream("stock", rival)
        stock[rival] = [a for a in arts if r.chance(0.72)]
    size = {}
    r = s.stream("sizes")
    for art in stock["kromwijk"]:
        x = r.between(1, 100)
        if x <= 12:
            size[art["article"]] = art["pack"] * 2 // 3
        elif x <= 20:
            size[art["article"]] = art["pack"] * 3 // 2
    sent = []
    for day in range(FIRST, 1):
        for rival in RIVAL_NAMES:
            if rival == "kromwijk" and day < KROM_DAY:
                continue
            r = s.stream("list", rival, day)
            lines = []
            for art in stock[rival]:
                name, base = art["article"], ours(art, day)
                pack = size.get(name, art["pack"]) if rival == "kromwijk" else art["pack"]
                x = r.between(1, 1000)
                if pack < art["pack"]:
                    cents = base - r.between(15, 90) if x <= 550 else base + r.between(0, 40)
                elif pack > art["pack"]:
                    cents = base + r.between(20, 200)
                elif x <= 75:
                    cents = base - r.between(10, 80)
                elif x <= 90:
                    cents = base - r.between(2, 9)
                else:
                    cents = base + r.between(0, 60)
                lines.append({"article": name, "pack": pack, "cents": max(cents, 25), "good": pack == art["pack"]})
            corrected = []
            if rival == "veemarkt" and day >= CORR_DAY:
                for line in lines:
                    base = ours(next(a for a in arts if a["article"] == line["article"]), day)
                    x = r.between(1, 1000)
                    if x <= 45:  # a typing mistake, put right at eleven
                        corrected.append(dict(line))
                        line["cents"] = max(base - r.between(60, 150), 25)
                    elif x <= 60:  # and now and then a price that came down after all
                        corrected.append(dict(line, cents=max(base - r.between(15, 60), 25)))
            sent.append({"rival": rival, "day": day, "at": s.at(day, "04:00") + r.between(0, 6000) * 1000, "lines": lines})
            if corrected:
                sent.append({"rival": rival, "day": day, "at": s.at(day, "11:00") + r.between(0, 1800) * 1000,
                             "lines": corrected})
    sent = sorted((x for x in sent if x["at"] <= s.end), key=lambda x: x["at"])
    number = s.stream("list numbers").between(5100, 5900)
    for one in sent:
        number += 1
        one["list"] = number
    return sent


def orders(s, arts):
    found, seen = [], set()
    for day in range(FIRST, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        for _ in range(110 if weekday(day) == 5 else 150):
            number = "TM%08d" % r.between(10000000, 89999999)
            if number in seen:
                continue
            seen.add(number)
            ordered = day - r.between(1, 3)
            picked = []
            while len(picked) < r.between(2, 5):
                art = r.pick(arts)
                if art not in picked:
                    picked.append(art)
            letter = "A" if r.chance(0.65) else "B"
            if day >= LATE_DAY and r.chance(0.18):
                letter = "L"
            lines = [{"art": a, "units": r.between(1, 3), "paid": ours(a, ordered)} for a in sorted(picked, key=lambda a: a["article"])]
            later, never = None, None
            if day >= DROP_DAY and r.chance(0.3):
                line = r.pick(lines)
                if r.chance(0.65):
                    later = (line, open_day(day + 1))
                else:
                    never = line
            found.append({"no": number, "day": day, "ordered": ordered, "shop": r.pick(SHOPS), "letter": letter, "lines": lines,
                          "later": later, "never": never, "made": s.at(ordered, "07:00") + r.between(0, 50000) * 1000})
    return found


def handovers(s, found):
    """What the drivers sent: [message] in the order of their ids. A message says the round, the records only a day."""
    r, sent = s.stream("handovers"), []
    for order in found:
        def when(day, letter):
            start, end = {"A": (7, 10), "B": (13, 17), "L": (22, 25)}[letter]
            return s.at(day) + start * HOUR + r.between(0, (end - start) * 3600) * 1000
        first = [l for l in order["lines"] if not (order["later"] and l is order["later"][0]) and l is not order["never"]]
        sent.append({"order": order, "lines": first, "day": order["day"], "round": round_id(s, order["day"], order["letter"]),
                     "at": when(order["day"], order["letter"]), "drop": 1})
        if order["later"]:
            line, day = order["later"]
            sent.append({"order": order, "lines": [line], "day": day, "round": round_id(s, day, "B"), "at": when(day, "B"),
                         "drop": 2})
    sent = sorted((x for x in sent if x["at"] <= s.end), key=lambda x: x["at"])
    number = s.stream("message ids").between(410000, 440000)
    for one in sent:
        number += r.between(1, 3)
        one["msg"] = "HM-%d" % number
        one["written"] = int((one["at"] - s.at(0)) // (24 * HOUR))  # the day of the clock
    return sent


class Prices:
    """What the rivals showed, as the released code read it and as the promise has it."""

    def __init__(self, sent):
        self.shown = {}  # (article, day): [(list, rival, cents, good size, at)]
        for one in sent:
            for line in one["lines"]:
                self.shown.setdefault((line["article"], one["day"]), []).append(
                    (one["list"], one["rival"], line["cents"], line["good"], one["at"]))

    def released(self, article, day, before):
        return min((x for x in self.shown.get((article, day), []) if x[4] < before), key=lambda x: (x[2], x[0]), default=None)

    def right(self, article, day, rivals=None, sizes=True, newest=True):
        rows = [x for x in self.shown.get((article, day), []) if (x[3] or not sizes) and (rivals is None or x[1] in rivals)]
        if newest:
            last = {}
            for x in sorted(rows):
                last[x[1]] = x
            rows = list(last.values())
        return min(rows, key=lambda x: (x[2], x[0]), default=None)


def paid_on(price, units, paid):
    return units * (paid - price) if price is not None and paid - price >= MIN_CENTS else 0


def asks(s, sent_h, prices):
    r, found = s.stream("asks"), []
    for one in sent_h:
        order = one["order"]
        if one["drop"] != 1 or one["day"] < ASK_DAY or not r.chance(0.4):
            continue
        good = []
        for line in one["lines"]:
            low = prices.right(line["art"]["article"], one["day"], rivals=("dirkzwager",))
            if low and line["paid"] - low[2] >= MIN_CENTS:
                good.append((line, low[2]))
        if not good:
            continue
        line, low = r.pick(good)
        found.append({"order": order, "line": line, "day": one["day"], "cents": line["units"] * (line["paid"] - low),
                      "at": one["at"] + r.between(60, 600) * 1000})
    found.sort(key=lambda x: x["at"])
    number = s.stream("ask ids").between(2100, 2900)
    for one in found:
        number += 1
        one["id"], one["msg"] = "MA-%d" % number, "AK-%d" % (number + 5000)
    return found


def paybacks(s, found, sent_h, prices, asked, by_hand):
    """The released night run, day by day."""
    made, done, by_order = [], set(), {}
    for one in sent_h:
        by_order.setdefault(one["order"]["no"], []).append(one)
    number = s.stream("payback ids").between(31000, 35000)
    asked_at = {(a["order"]["no"], a["line"]["art"]["article"]): a["at"] for a in asked}
    for day in range(FIRST + 1, 1):
        at = s.at(day, "02:30") + 500
        for order in sorted(found, key=lambda o: o["no"]):
            drops = [d for d in by_order.get(order["no"], []) if d["written"] < day and d["at"] < at]
            if not drops or order["no"] in done or (order["no"] in by_hand and by_hand[order["no"]][1] < day):
                continue
            came = min(d["written"] for d in drops)
            rows = []
            for line in order["lines"]:
                name = line["art"]["article"]
                if asked_at.get((order["no"], name), at) < at:
                    continue
                low = prices.released(name, came, at)
                if low and line["paid"] - low[2] >= MIN_CENTS:
                    rows.append((line, low))
            if not rows:
                continue
            number += 1
            done.add(order["no"])
            cents = sum(l["units"] * (l["paid"] - x[2]) for l, x in rows)
            made.append({"id": "MP-%d" % number, "order": order, "cents": cents, "made": day, "came": came, "rows": rows,
                         "line_at": at + len(made) % 997 * 3, "sent": None})
        if weekday(day) in (1, 3) and day < 0:
            for one in made:
                if one["sent"] is None and one["made"] <= day:
                    one["sent"] = day
    return made


def judge(s, found, sent_h, prices, asked, made):
    """What each order has against what the promise says, and which of the faults touched it."""
    by_order = {}
    for one in sent_h:
        by_order.setdefault(one["order"]["no"], []).append(one)
    paid = {m["order"]["no"]: m for m in made}
    ask_of = {}
    for a in asked:
        ask_of.setdefault(a["order"]["no"], set()).add(a["line"]["art"]["article"])
    out = {}
    for order in found:
        drops = by_order.get(order["no"], [])
        due, marks, under = 0, set(), []
        for drop in drops:
            for line in drop["lines"]:
                name = line["art"]["article"]
                if name in ask_of.get(order["no"], ()):
                    continue
                low = prices.right(name, drop["day"])
                cents = paid_on(low[2] if low else None, line["units"], line["paid"])
                due += cents
                if low and 0 < line["paid"] - low[2] < MIN_CENTS:
                    under.append((line, low, drop["day"]))
                wrong = prices.right(name, drop["day"], sizes=False)
                if paid_on(wrong[2] if wrong else None, line["units"], line["paid"]) != cents:
                    marks.add("size")
                wrong = prices.right(name, drop["day"], newest=False)
                if paid_on(wrong[2] if wrong else None, line["units"], line["paid"]) != cents:
                    marks.add("revision")
                if drop["written"] != drop["day"]:
                    wrong = prices.right(name, drop["written"])
                    if paid_on(wrong[2] if wrong else None, line["units"], line["paid"]) != cents:
                        marks.add("day")
        if order["later"] or order["never"]:
            line = order["later"][0] if order["later"] else order["never"]
            first = [d for d in drops if d["drop"] == 1]
            if first and line["art"]["article"] not in ask_of.get(order["no"], ()):
                low = prices.right(line["art"]["article"], first[0]["day"])
                before = paid_on(low[2] if low else None, line["units"], line["paid"])
                real = 0
                if order["later"] and any(d["drop"] == 2 for d in drops):
                    low = prices.right(line["art"]["article"], order["later"][1])
                    real = paid_on(low[2] if low else None, line["units"], line["paid"])
                if before != real:
                    marks.add("drops")
        net = paid[order["no"]]["cents"] if order["no"] in paid else 0
        out[order["no"]] = {"due": due, "net": net, "marks": marks, "under": under, "order": order, "drops": drops,
                            "payback": paid.get(order["no"]), "asked": ask_of.get(order["no"], set())}
    return out


def store_offers(conn, sent, rivals=None, since=FIRST):
    rows = [(one["list"], one["rival"], one["day"], line["article"], line["cents"]) for one in sent for line in one["lines"]
            if (rivals is None or one["rival"] in rivals) and one["day"] >= since]
    return rows


def records(s, arts, sent, found, sent_h, asked, made, by_hand, prices):
    lists_store = s.store(CO, "match_lists")
    lists_store.executemany("INSERT INTO articles VALUES (?, ?, ?, ?)", [(a["article"], a["name"], a["pack"], a["unit"]) for a in arts])
    offers = [(one["list"], one["rival"], s.day(one["day"]), line["article"], line["cents"]) for one in sent for line in one["lines"]]
    lists_store.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?, NULL)", offers)
    lists_store.commit()
    drops = s.store(CO, "match_drops")
    handed = [(d["msg"], d["order"]["no"], l["art"]["article"], l["units"], s.day(d["written"])) for d in sent_h for l in d["lines"]]
    drops.executemany("INSERT INTO handovers VALUES (?, ?, ?, ?, ?)", handed)
    drops.commit()
    pay = s.store(SW, "match_paybacks")
    pay.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(o["no"], o["shop"], s.day(o["ordered"])) for o in found])
    pay.executemany("INSERT INTO lines VALUES (?, ?, ?, ?)", [(o["no"], l["art"]["article"], l["units"], l["paid"]) for o in found
                                                            for l in o["lines"]])
    pay.executemany("INSERT INTO handed VALUES (?, ?, ?, ?, ?)", handed)
    pay.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?, NULL)", offers)
    pay.executemany("INSERT INTO asked VALUES (?, ?)", [(a["order"]["no"], a["line"]["art"]["article"]) for a in asked])
    for one in made:
        pay.execute("INSERT INTO paybacks VALUES (?, ?, ?, ?, ?, ?, NULL)", (
            one["id"], one["order"]["no"], one["cents"], "open" if one["sent"] is None else "sent", s.day(one["made"]),
            None if one["sent"] is None else s.day(one["sent"])))
        pay.executemany("INSERT INTO payback_lines VALUES (?, ?, ?, ?, ?)", [
            (one["id"], l["art"]["article"], l["units"], l["paid"], x[2]) for l, x in one["rows"]])
    pay.executemany("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", [
        (no, cents, s.day(day)) for no, (cents, day) in sorted(by_hand.items())])
    pay.commit()
    door = s.store(SW, "match_asks")
    door.executemany("INSERT INTO lines VALUES (?, ?, ?, ?)", [(o["no"], l["art"]["article"], l["units"], l["paid"]) for o in found
                                                             if o["day"] >= ASK_DAY for l in o["lines"]])
    door.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?, NULL)", [x for x in offers if x[1] == "dirkzwager"
                                                                       and x[2] >= s.day(ASK_DAY)])
    door.executemany("INSERT INTO asks VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (a["id"], a["msg"], a["order"]["no"], a["line"]["art"]["article"], a["line"]["units"], a["cents"], s.day(a["day"]))
        for a in asked])
    door.commit()
    shelf = s.store(SW, "match_reprice")
    shelf.executemany("INSERT INTO shelf VALUES (?, ?)", [(a["article"], ours(a, 0)) for a in arts])
    shelf.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?, NULL)", [x for x in offers if x[1] != "kromwijk"
                                                                        and x[2] >= s.day(-6)])
    counts = s.store(LS, "match_counts")
    counts.executemany("INSERT INTO ours VALUES (?, ?)", [(a["article"], ours(a, 0)) for a in arts])
    counts.executemany("INSERT INTO shown VALUES (?, ?, ?, ?, ?)", [x for x in offers if x[2] >= s.day(-6)])


def books(s, found, made, asked):
    """What the books took in and what the released code booked of it."""
    store, r = s.store(LS, "match_books"), s.stream("books")
    incoming = []
    for one in asked:
        incoming.append({"ref": one["id"], "order": one["order"], "cents": one["cents"], "at": one["at"] + r.between(120, 3000) * 1000,
                         "day": one["day"]})
    for one in made:
        incoming.append({"ref": one["id"], "order": one["order"], "cents": one["cents"], "at": one["line_at"] + r.between(5, 900) * 1000,
                         "day": one["made"]})
    for row in list(incoming):
        if r.chance(0.03):  # nothing heard, so it is sent again
            incoming.append(dict(row, at=row["at"] + r.between(20, 200) * 1000))
    incoming = sorted((x for x in incoming if x["at"] < s.at(0, "03:10")), key=lambda x: x["at"])
    number = r.between(700100, 720000)
    for row in incoming:
        number += r.between(1, 3)
        row["msg"] = "MS-%d" % number
        row["written"] = int((row["at"] - s.at(0)) // (24 * HOUR))
    entry, taken, entries = r.between(61000, 64000), set(), []
    for day in range(FIRST, 1):
        run = s.at(day, "03:10")
        ms = run + 400
        for row in incoming:
            if row.get("done") or row["at"] >= run:
                continue
            row["done"] = True
            key = row["order"]["no"]
            row["entry"] = None
            if key in taken:
                continue
            taken.add(key)
            entry, ms = entry + 1, ms + r.between(3, 30)
            row["entry"] = "MB-%d" % entry
            entries.append({"id": row["entry"], "shop": row["order"]["shop"], "ref": row["ref"], "order": key,
                            "cents": -row["cents"], "day": day, "msg": row["msg"], "ms": ms})
    store.executemany("INSERT INTO incoming VALUES (?, ?, 'payback', ?, ?, ?, ?)", [
        (x["msg"], x["ref"], x["order"]["shop"], x["order"]["no"], x["cents"], s.day(x["written"])) for x in incoming])
    store.executemany("INSERT INTO entries VALUES (?, ?, 'payback', ?, ?, ?, ?, NULL, ?)", [
        (e["id"], e["shop"], e["ref"], e["order"], e["cents"], s.day(e["day"]), e["msg"]) for e in entries])
    for monday in (-11, -4):
        for shop in SHOPS:
            cents = sum(e["cents"] for e in entries if e["shop"] == shop and monday - 7 <= e["day"] < monday)
            ident = "MT-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("match-books", "mb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()
    return incoming, entries


def logs(s, arts, sent, found, sent_h, asked, made, incoming, entries, by_hand, marks):
    """The log lines of all modules, with the tags an answer can cite them by."""
    r = s.stream("lines")
    tag = lambda key: marks.get(key, [])
    for one in sent:
        ms = one["at"]
        for line in one["lines"]:
            ms += r.between(1, 4)
            s.log("match-lists", "ml-1", ms, "INFO", "take", "line taken list=%d rival=%s article=%s pack=%d cents=%d" % (
                one["list"], one["rival"], line["article"], line["pack"], line["cents"]), *tag(("line", one["list"], line["article"])))
        s.log("match-lists", "ml-1", ms + 20, "INFO", "take", "list done list=%d lines=%d taken=%d" % (
            one["list"], len(one["lines"]), len(one["lines"])), *tag(("done", one["list"])))
    for d in sent_h:
        s.log("match-drops", "md-1", d["at"] + 800, "INFO", "take", "handed over msg=%s order=%s round=%s articles=%d" % (
            d["msg"], d["order"]["no"], d["round"], len(d["lines"])), *tag(("handed", d["msg"])))
        s.log("match-paybacks", "mp-1", d["at"] + r.between(120, 3600) * 1000, "INFO", "feed",
              "hand-over taken over msg=%s order=%s lines=%d" % (d["msg"], d["order"]["no"], len(d["lines"])),
              *tag(("feed", d["msg"])))
    for o in found:
        s.log("match-paybacks", "mp-1", o["made"] + r.between(60, 3000) * 1000, "INFO", "feed",
              "order taken over order=%s lines=%d cents=%d" % (o["no"], len(o["lines"]),
                                                                sum(l["units"] * l["paid"] for l in o["lines"])))
    for one in made:
        s.log("match-paybacks", "mp-1", one["line_at"], "INFO", "run", "payback made payback=%s order=%s cents=%d lines=%d" % (
            one["id"], one["order"]["no"], one["cents"], len(one["rows"])), *tag(("payback", one["id"])))
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "02:30") + 6000
        s.log("match-paybacks", "mp-1", ms, "INFO", "run", "run finished made=%d" % sum(m["made"] == day for m in made))
        if weekday(day) in (1, 3) and day < 0:
            out = [m for m in made if m["sent"] == day]
            s.log("match-paybacks", "mp-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent paybacks=%d cents=%d" % (len(out), sum(m["cents"] for m in out)))
    for a in asked:
        s.log("match-asks", "ma-1", a["at"], "INFO", "ask", "ask paid ask=%s msg=%s order=%s article=%s cents=%d" % (
            a["id"], a["msg"], a["order"]["no"], a["line"]["art"]["article"], a["cents"]), *tag(("ask", a["id"])))
    for x in incoming:
        s.log("match-books", "mb-1", x["at"] + 30, "INFO", "feed", "message in msg=%s ref=%s order=%s cents=%d" % (
            x["msg"], x["ref"], x["order"]["no"], x["cents"]), *tag(("in", x["msg"])))
    for e in entries:
        s.log("match-books", "mb-1", e["ms"], "INFO", "book", "entry booked entry=%s kind=payback ref=%s shop=%s cents=%d" % (
            e["id"], e["ref"], e["shop"], e["cents"]), *tag(("booked", e["ref"])))
    proposals, counts = s.store(SW, "match_reprice"), s.store(LS, "match_counts")  # what the nights have left behind
    for day in range(FIRST, 1):
        for n, art in enumerate(arts):
            low = [line for one in sent if one["day"] == day - 1 and one["rival"] == "dirkzwager" for line in one["lines"]
                   if line["article"] == art["article"] and line["cents"] < ours(art, day - 1)]
            if low:
                cents = min(x["cents"] for x in low)
                proposals.execute("INSERT INTO proposals VALUES (?, ?, ?)", (s.day(day), art["article"], cents))
                s.log("match-reprice", "mr-1", s.at(day, "04:00") + 300 + n * 4, "INFO", "run",
                      "price proposed article=%s day=%s cents=%d ours=%d" % (art["article"], s.day(day), cents, ours(art, day - 1)))
        for n, rival in enumerate(RIVAL_NAMES):
            many = sum(line["cents"] < ours(next(a for a in arts if a["article"] == line["article"]), day)
                       for one in sent if one["day"] == day and one["rival"] == rival for line in one["lines"])
            if many and day < 0:
                counts.execute("INSERT INTO counts VALUES (?, ?, ?)", (s.day(day), rival, many))
                s.log("match-counts", "mc-1", s.at(day, "23:50") + 300 + n * 9, "INFO", "count", "counted day=%s rival=%s cheaper=%d"
                      % (s.day(day), rival, many))
    proposals.commit()
    counts.commit()


def background(s):
    hosts = (("ml-1", "match-lists"), ("md-1", "match-drops"), ("mp-1", "match-paybacks"), ("ma-1", "match-asks"),
             ("mr-1", "match-reprice"), ("mb-1", "match-books"), ("mc-1", "match-counts"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 6):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 12)):
            s.log("match-paybacks", "mp-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))
        for _ in range(r.between(3, 8)):
            s.log("match-lists", "ml-1", s.at(day, "06:00") + r.between(0, 20000000), "WARN", "take",
                  "list of a rival is late minutes=%d" % r.between(10, 90))


# -- the truth and the complaints ---------------------------------------------------------------

def till(s, verdicts):
    """Orders support paid from the till, in full: ones the run found nothing for though the promise owes them money, and
    ones where nothing was wrong, paid the day they were delivered, before the night run came to them."""
    missed = sorted(no for no, v in verdicts.items() if v["net"] == 0 and v["due"] > 0 and v["marks"] == {"day"}
                    and v["order"]["day"] <= -2 and not v["asked"])
    quick = sorted(no for no, v in verdicts.items() if v["due"] > 0 and not v["marks"] and -3 <= v["order"]["day"] <= -1
                   and not v["asked"])
    r = s.stream("till")
    found = {no: (verdicts[no]["due"], -r.between(0, 1)) for no in missed[:3]}
    found.update((no, (verdicts[no]["due"], verdicts[no]["order"]["day"])) for no in quick[:2])
    return found


def amounts(v, on, prices):
    """{article: cents} an order gets when the faults in on are at work and no other."""
    every = min((d["written"] if "day" in on else d["day"] for d in v["drops"]), default=None)
    out = {}
    for line in v["order"]["lines"]:
        name = line["art"]["article"]
        handed = [d["written"] if "day" in on else d["day"] for d in v["drops"] if any(x is line for x in d["lines"])]
        if "drops" in on and every is not None:
            handed = [every]
        out[name] = 0
        for day in handed if name not in v["asked"] else ():
            low = prices.right(name, day, sizes="size" not in on, newest="revision" not in on)
            out[name] += paid_on(low[2] if low else None, line["units"], line["paid"])
    return out


def only(v, on, prices):
    """Whether the payback of an order, line for line, is what these faults alone make of it."""
    had = {line["art"]["article"]: line["units"] * (line["paid"] - low[2]) for line, low in v["payback"]["rows"]} \
        if v["payback"] else {}
    return all(had.get(name, 0) == cents for name, cents in amounts(v, on, prices).items())


TOLD = (3, 8, 16, 0, 12, 6, 14, 11, 1, 9, 17, 4, 7, 19, 13, 2, 10, 18, 5, 15)


def complaints(s, verdicts, made, incoming, by_hand, prices):
    """The numbered list of HB-2640: [(text, fault or None)], each from the records and with one thing behind it at most."""
    booked = {x["ref"] for x in incoming if x.get("entry")}
    lost = {x["order"]["no"] for x in incoming if x["ref"] not in booked}
    used = set()
    ordered = [verdicts[no] for no in sorted(verdicts)]

    def pick(test):
        for v in ordered:
            if v["order"]["no"] not in used and v["order"]["no"] not in by_hand and test(v):
                used.add(v["order"]["no"])
                return v
        raise LookupError("no order for a report")

    money = lambda v, fault: (v["marks"] == {fault} and v["order"]["no"] not in lost and v["net"] != v["due"]
                              and only(v, {fault}, prices))
    no = lambda v: v["order"]["no"]
    shop = lambda v: v["order"]["shop"].capitalize()
    name = lambda v, line: line["art"]["name"]
    day = lambda v: s.day(v["order"]["day"])
    more = lambda v: v["net"] > v["due"]
    less = lambda v: v["net"] < v["due"]
    lines = []
    a = pick(lambda v: money(v, "size") and more(v) and v["payback"])
    lines.append(("Shop in %s: we paid back %s on order %s. Our man went to look, and we were not dearer at all." % (
        shop(a), euro(a["net"]), no(a)), "size"))
    b = pick(lambda v: money(v, "size") and more(v) and v["payback"])
    lines.append(("Buyers: order %s got %s. I can't find a price that is that far under ours anywhere." % (no(b), euro(b["net"])),
                  "size"))
    c = pick(lambda v: money(v, "size") and more(v) and v["payback"] and v["order"]["shop"] != a["order"]["shop"])
    lines.append(("Shop in %s: order %s, %s on our account for it. Please check, it looks far too much." % (
        shop(c), no(c), euro(c["net"])), "size"))
    d = pick(lambda v: money(v, "revision") and v["payback"] and v["order"]["day"] >= -7)
    lines.append(("Shop in %s: order %s got %s back. Veemarkt says they never charged that little that day." % (
        shop(d), no(d), euro(d["net"])), "revision"))
    e = pick(lambda v: money(v, "revision") and v["payback"] and v["order"]["day"] <= -3)
    lines.append(("Order %s, %s back. His neighbour ordered the same and got less, so which of them is it?" % (no(e), euro(e["net"])),
                  "revision"))
    f = pick(lambda v: money(v, "revision") and v["payback"])
    lines.append(("Buyers: the payback on order %s is bigger than any price we saw from a rival makes it." % no(f), "revision"))
    g = pick(lambda v: money(v, "day") and less(v) and v["order"]["letter"] == "L" and v["order"]["day"] <= -2)
    lines.append(("Order %s, came late in the evening on %s. Has the folder of that day and it was cheaper elsewhere. He got %s." % (
        no(g), day(g), euro(g["net"]) if g["net"] else "nothing"), "day"))
    h = pick(lambda v: money(v, "day") and v["order"]["letter"] == "L" and v["order"]["day"] <= -2)
    lines.append(("Order %s, brought on %s close to midnight. The amount is not what he works out from that day, %s it says." % (
        no(h), day(h), euro(h["net"])), "day"))
    never = lambda v: v["order"]["never"] is not None
    later = lambda v: v["order"]["later"] is not None and any(x["drop"] == 2 for x in v["drops"])
    i = pick(lambda v: money(v, "drops") and never(v) and more(v) and v["order"]["day"] <= -2)
    lines.append(("Order %s, was paid back for %s, which never turned up at his door." % (
        no(i), name(i, i["order"]["never"])), "drops"))
    j = pick(lambda v: money(v, "drops") and later(v) and more(v) and v["order"]["later"][1] <= -2)
    lines.append(("Order %s, the %s came a day after the rest. The money for it was made before it was in his house." % (
        no(j), name(j, j["order"]["later"][0])), "drops"))
    k = pick(lambda v: money(v, "drops") and later(v) and less(v) and v["order"]["later"][1] <= -2)
    lines.append(("Order %s, the %s came the next day, and on that day it was cheaper at a rival. Nothing for that." % (
        no(k), name(k, k["order"]["later"][0])), "drops"))
    ask_and_pay = lambda v: (v["asked"] and v["order"]["no"] in lost and v["payback"] and not v["marks"]
                             and only(v, set(), prices))
    for n, text in enumerate((
            "Shop in %s: order %s, the customer was credited at the door and paid again after. Our statement has one of the two.",
            "Shop in %s: what we pay for order %s is less than what the customer says he got back.",
            "Shop in %s: order %s had two lots of money back, we find one.")):
        v = pick(ask_and_pay)
        lines.append((text % (shop(v), no(v)), "books"))
    clean = lambda v: not v["marks"] and v["order"]["no"] not in lost and (v["order"]["no"] in by_hand or only(v, set(), prices))
    under = pick(lambda v: clean(v) and v["due"] == 0 and v["net"] == 0 and v["under"] and v["order"]["day"] <= -2 and not v["asked"])
    line, low, _ = under["under"][0]
    lines.append(("Order %s, saw the %s %d cents cheaper at %s on the day and got nothing." % (
        no(under), line["art"]["name"], line["paid"] - low[2], low[1].capitalize()), None))

    def cheaper_when_ordered(v):
        o = v["order"]
        if not (clean(v) and v["due"] == 0 and v["net"] == 0 and o["day"] <= -2 and not v["asked"]):
            return False
        for l in o["lines"]:
            low = prices.right(l["art"]["article"], o["ordered"])
            if low and l["paid"] - low[2] >= MIN_CENTS:
                return True
        return False
    w = pick(cheaper_when_ordered)
    lines.append(("Order %s, says one thing was cheaper elsewhere the day he ordered, and nothing came." % no(w), None))
    y = pick(lambda v: clean(v) and v["net"] == v["due"] and v["due"] > 0 and v["payback"] and v["payback"]["made"] == 0)
    lines.append(("Order %s, delivered yesterday and no money on the account yet." % no(y), None))
    z = pick(lambda v: clean(v) and v["asked"] and v["due"] == 0 and v["net"] == 0 and v["order"]["day"] <= -2)
    lines.append(("Order %s, got credit at the door and asks for the same money in the transfer." % no(z), None))
    t = next(verdicts[n] for n in sorted(by_hand) if not verdicts[n]["marks"] and all(  # no fault has anything to do with it
        amounts(verdicts[n], {fault}, prices) == amounts(verdicts[n], set(), prices)
        for fault in ("size", "revision", "day", "drops")))
    used.add(no(t))
    lines.append(("Order %s, support paid him %s in cash, now he wants to know if it comes by transfer too." % (
        no(t), euro(by_hand[no(t)][0])), None))

    def dearer_since(v):
        o = v["order"]
        return (clean(v) and v["net"] == v["due"] and v["due"] > 0 and o["day"] >= PRICE_DAY and o["ordered"] < PRICE_DAY
                and v["payback"] and v["payback"]["sent"] is not None
                and any(l["paid"] != ours(l["art"], 0) for l, _ in v["payback"]["rows"]))
    q = pick(dearer_since)
    lines.append(("Order %s, the difference was worked out on the price he paid and not on the new one. Right or wrong?" % no(q), None))
    return [lines[n] for n in TOLD]  # in the order they came in, which says nothing about what is behind them


def tried(arts, sent):
    """What a buyer would get to see of Veemarkt for one article of yesterday: the price typed wrong, the name and the price
    that was meant."""
    yesterday = {}
    for one in sent:
        if one["day"] == -1:
            for line in one["lines"]:
                yesterday.setdefault((one["rival"], line["article"]), []).append(line["cents"])
    for art in arts:
        said = yesterday.get(("veemarkt", art["article"]), ())
        other = min(yesterday.get(("dirkzwager", art["article"]), (10 ** 6,)))
        if len(said) == 2 and said[0] < min(ours(art, -1), other) and said[1] > said[0]:
            return euro(said[0]), art["name"], euro(said[1])
    raise LookupError("no line of Veemarkt was put right yesterday")


def tracker(s, lines, by_hand, arts, sent):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2640, "bug", "open", s.at(-3, "09:30"), "What customers, shops and buyers say about the price match",
             "Everything that comes in about the promise, in one list, so that nothing gets lost. I add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:10"),
               "Look at the new shelf prices of Monday (HB-2648) first. Now the run compares with a price he did not pay."),
              ("Sanne de Wit", s.at(-2, "11:00"), "My bet is on match-lists 1.3.0, reading a list line by line. Since then offers "
               "go missing."),
              ("Sanne de Wit", s.at(-1, "14:00"), "Paid these from the till in full, because they would not wait: %s. They are in "
               "`by_hand`, please nobody pays them again." % ", ".join(sorted(by_hand))),
              ("Sanne de Wit", s.at(0, "08:45"), "%d now. Not all one thing, and some may be nothing. The people who called want "
               "an answer, so for each one I would like to know what it was." % len(lines))],
             links=(2646, 2648, 2641))
    s.ticket(2641, "task", "done", s.at(-20, "10:00"), "We match Kromwijk too",
             "Third rival on the list, from %s. Their lists come in like the others." % s.day(KROM_DAY),
             [("Mirela Dobre", s.at(KROM_DAY, "03:30"), "Added on the host (`rivals`). Their first list is in.")])
    s.ticket(2642, "task", "done", s.at(-13, "15:30"), "Veemarkt corrects its lists during the day",
             "When a price was typed wrong they send the lines again, as a new list, around eleven.",
             [("Joris Feenstra", s.at(-12, "09:00"), "Then the newer line is what they charged that day, and the older one never "
               "was. The other lines of the first list stand."),
              ("Mirela Dobre", s.at(CORR_DAY, "09:15"), "They start today.")])
    s.ticket(2643, "task", "done", s.at(-14, "09:40"), "A late round, until one in the morning",
             "From %s we deliver until 01:00 for people who work late." % s.day(LATE_DAY),
             [("Joris Feenstra", s.at(-12, "13:00"), "A door at half past midnight belongs to the day the round started. That is "
               "the delivery day, for the customer and for the promise."),
              ("Mirela Dobre", s.at(LATE_DAY, "08:00"), "Starts tonight.")])
    s.ticket(2644, "task", "done", s.at(-12, "10:30"), "An order no longer waits for the last thing",
             "Until now a hall holds an order back until everything is there. From %s what is there goes out, and the rest "
             "comes the next day or not at all." % s.day(DROP_DAY),
             [("Joris Feenstra", s.at(-11, "16:00"), "For the match: each thing is compared at the price of the day it was handed "
               "over, for as many as he got. What did not come gets nothing."),
              ("Mirela Dobre", s.at(DROP_DAY, "07:00"), "On from today.")])
    s.ticket(2645, "task", "done", s.at(-11, "11:00"), "Settle a match at the door",
             "From %s a customer can say at the door what he saw cheaper, and gets the difference as credit at once." % s.day(ASK_DAY),
             [("Noor Haddou", s.at(-9, "10:20"), "The books of the shops take those like any payback, under their own id. An "
               "order can then have more than one amount back."),
              ("Mirela Dobre", s.at(ASK_DAY, "07:00"), "The drivers have the button.")])
    s.ticket(2646, "task", "open", s.at(-6, "09:00"), "Price match: figures for the quarter",
             "On %s I take what was paid back, what is still to go out and the accounts of the shops out of the stores, as they "
             "stand then. Whatever a customer still has to get, or is wrongly on an account, ends up in the figures that way." % s.day(5))
    s.ticket(2647, "task", "open", s.at(-4, "15:00"), "Follow Veemarkt's prices too",
             "From %s the buyers want proposals from Veemarkt as well as Dirkzwager." % s.day(3),
             [("Mirela Dobre", s.at(-2, "10:00"), "A setting on the host, nothing else to do as far as I know."),
              ("Sander Kuipers", s.at(0, "08:00"), "Tried it on a copy with yesterday's lists: it proposes %s for %s. Veemarkt "
               "sent that line again at eleven, with %s." % tried(arts, sent))], links=(2642,))
    s.ticket(2648, "task", "done", s.at(-12, "14:00"), "New shelf prices from Monday",
             "About a fifth of the articles get a few cents dearer on %s. An order keeps the prices it was placed with." % s.day(PRICE_DAY),
             [("Sander Kuipers", s.at(PRICE_DAY, "06:00"), "Set.")])
    s.ticket(2649, "task", "done", s.on("2026-01-13T09:00"), "Who we list for the promise",
             "A rival is listed when he sells our articles in our sizes and sends us a list. Then a line is a price for the same "
             "thing and nothing has to be checked.",
             [("Sander Kuipers", s.on("2026-01-20T11:00"), "And an order comes in one go, so an order has one payback at most.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("match-drops", CO, "1.0.0", DROPPED, "Mirela Dobre", -60, -59)
    out("match-lists", CO, "1.0.0", LISTS, "Mirela Dobre", -58, -57)
    out("match-paybacks", SW, "1.0.0", PAYBACKS, "Sander Kuipers", -57, -56)
    out("match-books", LS, "1.0.0", "books: what the paybacks cost each shop", "Noor Haddou", -53, -52)
    out("match-counts", LS, "1.0.0", "counts: how often a rival is cheaper", "Noor Haddou", -52, -51)
    out("match-reprice", SW, "1.0.0", REPRICE, "Sander Kuipers", -45, -44)
    out("match-drops", CO, "1.1.0", AGAIN, "Mirela Dobre", -43, -42)
    out("match-paybacks", SW, "1.1.0", SEND, "Sander Kuipers", -38, -37)
    out("match-paybacks", SW, "1.2.0", RIVALS, "Sander Kuipers", -36, -35)
    out("match-books", LS, "1.1.0", ONCE, "Noor Haddou", -31, -30)
    out("match-paybacks", SW, "1.3.0", TILL, "Sander Kuipers", -29, -28)
    out("match-asks", SW, "1.0.0", ASKS, "Sander Kuipers", -24, -23)
    out("match-paybacks", SW, "1.4.0", ASKS, "Sander Kuipers", -24, -23)
    out("match-paybacks", SW, "1.5.0", MINIMUM, "Sander Kuipers", -22, -21)
    out("match-books", LS, "1.2.0", STATEMENTS, "Noor Haddou", -20, -19)
    out("match-reprice", SW, "1.1.0", PROPOSED, "Sander Kuipers", -19, -18)
    out("match-lists", CO, "1.3.0", BYLINE, "Mirela Dobre", -10, RELEASE_DAY, "not-release")
    s.setting("match-lists", "staging", s.at(KROM_DAY - 2, "09:00"), "rivals", ["dirkzwager", "veemarkt", "kromwijk"], "Mirela Dobre",
              "HB-2641")
    s.setting("match-lists", "prod", s.at(KROM_DAY, "00:30"), "rivals", ["dirkzwager", "veemarkt", "kromwijk"], "Mirela Dobre",
              "HB-2641")


def build(s):
    arts = catalogue(s)
    sent = lists(s, arts)
    found = orders(s, arts)
    sent_h = handovers(s, found)
    prices = Prices(sent)
    asked = asks(s, sent_h, prices)
    first = paybacks(s, found, sent_h, prices, asked, {})
    by_hand = till(s, judge(s, found, sent_h, prices, asked, first))
    made = paybacks(s, found, sent_h, prices, asked, by_hand)
    verdicts = judge(s, found, sent_h, prices, asked, made)
    records(s, arts, sent, found, sent_h, asked, made, by_hand, prices)
    incoming, entries = books(s, found, made, asked)
    lines = complaints(s, verdicts, made, incoming, by_hand, prices)

    marks = {}

    def mark(key, *tags):
        marks.setdefault(key, []).extend(t for t in tags if t not in marks.get(key, []))

    # the lines of another size, and what they paid out
    right_size = {(one["list"], line["article"]): line["good"] for one in sent for line in one["lines"]}
    sizes = []
    for one in sent:
        for line in one["lines"]:
            if not line["good"]:
                sizes.append("%d,%s\n" % (one["list"], line["article"]))
                s.mark("%d %s" % (one["list"], line["article"]), "size-offer")  # spoiled, whether a payback went by it or not
                mark(("line", one["list"], line["article"]), "size-line")
                if one["day"] < RELEASE_DAY:  # taken like that before the release that is suspected
                    s.mark("%d %s" % (one["list"], line["article"]), "before-release")
                    mark(("line", one["list"], line["article"]), "before-release")
    s.sheet("sizes", "list,article\n" + "".join(sizes))
    newest = {}
    for one in sent:
        for line in one["lines"]:
            newest[(one["rival"], one["day"], line["article"])] = one["list"]
    replaced = {(one["list"], line["article"]) for one in sent for line in one["lines"]
                if newest[(one["rival"], one["day"], line["article"])] != one["list"]}
    s.sheet("rounds", "msg,day\n" + "".join("%s,%s\n" % (d["msg"], s.day(d["day"])) for d in sent_h if d["written"] != d["day"]))
    late = {d["msg"]: d for d in sent_h if d["written"] != d["day"]}
    for d in late.values():
        s.mark(d["msg"], "late-record")
        mark(("handed", d["msg"]), "late-line")
        mark(("feed", d["msg"]), "late-line")
    booked = {x["ref"] for x in incoming if x.get("entry")}
    later_of = {o["no"]: o["later"][0] if o["later"] else o["never"] for o in found if o["later"] or o["never"]}
    when = {d["msg"]: d for d in sent_h}
    for one in made:
        no = one["order"]["no"]
        v = verdicts[no]
        wrong = v["net"] != v["due"]
        tags = []
        for line, x in one["rows"]:
            name = line["art"]["article"]
            if (x[0], name) in right_size and not right_size[(x[0], name)]:
                tags += ["size-offer", "size-line"]
                s.mark("%d %s" % (x[0], name), "size-offer")
                mark(("line", x[0], name), "size-line")
            if (x[0], name) in replaced:
                tags += ["replaced", "replaced-line"]
                s.mark("%d %s" % (x[0], name), "replaced")
                mark(("line", x[0], name), "replaced-line")
                rival = next(o["rival"] for o in sent if o["list"] == x[0])
                day_of = next(o["day"] for o in sent if o["list"] == x[0])
                mark(("line", newest[(rival, day_of, name)], name), "replaced-line")
            handed = [d for d in v["drops"] if any(l is line for l in d["lines"])]
            if any(d["written"] != d["day"] for d in handed):
                tags += ["late-record", "late-line"]
            if later_of.get(no) is line and (not handed or all(d["drop"] == 2 for d in handed)):
                tags += ["early", "early-line"]
        if "day" in v["marks"] and wrong:
            tags += ["late-record", "late-line"]
        if "size" in v["marks"] and wrong:
            tags += ["size-offer", "size-line"]
        if "revision" in v["marks"] and wrong:
            tags += ["replaced", "replaced-line"]
        if "drops" in v["marks"] and wrong:
            tags += ["early", "early-line"]
        tags = sorted(set(tags))
        for d in v["drops"] if wrong else ():
            if "early" in tags:  # what came when shows it as well as the payback does
                mark(("handed", d["msg"]), "early-line")
                mark(("feed", d["msg"]), "early-line")
        if wrong:
            tags += ["not-price"] + (["before-price"] if one["made"] < PRICE_DAY else []) + (
                ["before-release"] if one["made"] < RELEASE_DAY else [])
        elif one["made"] > PRICE_DAY and any(l["paid"] != ours(l["art"], 0) for l, _ in one["rows"]):
            tags += ["right-old-price"]
        s.mark(one["id"], *[t for t in tags if not t.endswith("-line")])
        mark(("payback", one["id"]), *[t for t in tags if t.endswith("-line") or t in ("not-price", "before-price", "right-old-price",
                                                                                      "before-release")])
    # what the books left out
    for x in incoming:
        if x["ref"] not in booked:
            s.mark(x["ref"], "unbooked")
            s.mark(x["msg"], "unbooked")
            mark(("in", x["msg"]), "unbooked-line")
            mark(("payback", x["ref"]), "unbooked-line")
            mark(("ask", x["ref"]), "unbooked-line")
    skipped = {x["order"]["no"] for x in incoming if x["ref"] not in booked}
    for x in incoming:
        if x["ref"] in booked and x["order"]["no"] in skipped:  # the one that is there, beside which the other is missing
            mark(("booked", x["ref"]), "unbooked-line")
    for one in sent:
        if one["day"] >= RELEASE_DAY:
            mark(("done", one["list"]), "not-release")
    logs(s, arts, sent, found, sent_h, asked, made, incoming, entries, by_hand, marks)
    background(s)
    tracker(s, lines, by_hand, arts, sent)
    releases(s)
    s.fault("size", (CO, LISTS, [_TAKE]), (s.day(KROM_DAY), s.day(KROM_DAY + 1)), ("size-offer", "size-line"))
    s.fault("revision", (SW, RIVALS, [_PRICE]), (s.day(CORR_DAY), s.day(CORR_DAY + 1)), ("replaced", "replaced-line"))
    s.fault("day", (CO, DROPPED, [_DROPS]), (s.day(LATE_DAY + 1), s.day(LATE_DAY)), ("late-record", "late-line"))
    s.fault("drops", (SW, PAYBACKS, [_RUN]), (s.day(DROP_DAY), s.day(DROP_DAY + 1)), ("early", "early-line"))
    lost = s.day(min(x["written"] for x in incoming if x["ref"] not in booked))  # when an order first has both is up to chance
    s.fault("books", (LS, ONCE, [_BOOK]), (lost,), ("unbooked", "unbooked-line"))
    s.lead("price", "the new shelf prices of Monday, HB-2648", r"shelf|2648|new price|price change",
           ["before-price", "right-old-price", "not-price"])
    s.lead("release", "match-lists 1.3.0, reading a list line by line", r"1\.3\.0|line by line|release",
           ["not-release", "before-release"])
    s.neighbour(SW, REPRICE)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_ORDERED = "when the orders were placed, before the fault had anything to work on"
_PAID = "when paybacks of such orders were made, after the first spoiled record"
_SENT = "when paybacks of such orders went to the bank, days after they were made"
NOT_SINCE = {
    "size": {-4: _ORDERED},
    "revision": {-4: _ORDERED},
    "day": {-11: _ORDERED, -6: _PAID, -3: _SENT},
    "drops": {-9: _ORDERED, -3: _SENT},
    "books": {-4: "a settlement at the door of that day is booked as it should be; the first payback the books leave out is later",
              -3: _SENT, -2: _ORDERED},
}
